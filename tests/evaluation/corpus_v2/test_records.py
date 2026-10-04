"""The durable, append-only study record store (-004 F3/F5): hash-chained
streams, exclusive leases, content-addressed blobs and git publication to an
owner-chosen remote. Every remote here is a temporary local bare repository."""

from __future__ import annotations

import json
import tempfile
import threading
import time
import unittest
from pathlib import Path

from investment_engine.evaluation.corpus_v2.extraction import (
    EXTRACTION_PROMPT_003,
    EXTRACTOR_CONFIG_004,
    ExtractionStatus,
    content_sha256,
    derive_validated_extraction,
    extract_document,
    extraction_identity,
    extraction_stream,
)
from investment_engine.evaluation.corpus_v2.records import (
    ConcurrentWriterError,
    GitPublisher,
    RecordIntegrityError,
    RecordStore,
    RecordStoreError,
)

from tests.evaluation.corpus_v2.git_fixtures import BRANCH, IsolatedGit
from tests.evaluation.corpus_v2.test_extraction import DOCUMENT, FakeProvider, _Clock


def _extract(provider, store):
    return extract_document(
        document_text=DOCUMENT, prompt=EXTRACTION_PROMPT_003, config=EXTRACTOR_CONFIG_004, provider=provider, store=store,
        clock=_Clock(), sleep=lambda seconds: None,
    )


class StreamTests(unittest.TestCase):
    def setUp(self):
        self._directory = tempfile.TemporaryDirectory()
        self.addCleanup(self._directory.cleanup)
        self.store = RecordStore(Path(self._directory.name))

    def test_appending_requires_the_lease_and_chains_records(self):
        with self.assertRaises(RecordStoreError):
            self.store.append("test/alpha", "NOTE", {"n": 1})
        with self.store.lease("test/alpha"):
            first = self.store.append("test/alpha", "NOTE", {"n": 1})
            second = self.store.append("test/alpha", "NOTE", {"n": 2})
        self.assertEqual((first.sequence, second.sequence), (1, 2))
        self.assertIsNone(first.previous_record_hash)
        self.assertEqual(second.previous_record_hash, first.record_hash)
        self.assertEqual(self.store.records("test/alpha"), (first, second))

    def test_a_removed_or_edited_record_is_detected(self):
        with self.store.lease("test/alpha"):
            first = self.store.append("test/alpha", "NOTE", {"n": 1})
            self.store.append("test/alpha", "NOTE", {"n": 2})
        path = self.store.record_path(first)
        original = path.read_text()
        path.write_text(original.replace('"n": 1', '"n": 5'))
        with self.assertRaises(RecordIntegrityError):
            self.store.records("test/alpha")
        path.unlink()
        with self.assertRaises(RecordIntegrityError):
            self.store.records("test/alpha")

    def test_records_are_never_overwritten(self):
        with self.store.lease("test/alpha"):
            record = self.store.append("test/alpha", "NOTE", {"n": 1})
        path = self.store.record_path(record)
        with self.assertRaises(FileExistsError):
            with open(path, "x"):
                pass

    def test_leases_exclude_other_threads_and_are_not_reentrant(self):
        order = []
        entered = threading.Event()

        def holder():
            with self.store.lease("test/alpha"):
                entered.set()
                time.sleep(0.3)
                order.append("holder-done")

        thread = threading.Thread(target=holder)
        thread.start()
        entered.wait()
        with RecordStore(self.store.root).lease("test/alpha"):
            order.append("second-entered")
        thread.join()
        self.assertEqual(order, ["holder-done", "second-entered"])
        with self.store.lease("test/alpha"):
            with self.assertRaises(RecordStoreError):
                with self.store.lease("test/alpha"):
                    pass

    def test_blobs_are_content_addressed_and_verified(self):
        sha = self.store.put_blob(b"raw capture bytes")
        self.assertEqual(self.store.get_blob(sha), b"raw capture bytes")
        (self.store.root / "blobs" / sha[:2] / sha).write_bytes(b"tampered")
        with self.assertRaises(RecordIntegrityError):
            self.store.get_blob(sha)

    def test_stream_names_are_validated(self):
        for bad in ("", "../escape", "Upper/start", "a//b"):
            with self.subTest(name=bad), self.assertRaises(ValueError):
                self.store.records(bad)


class DurablePublicationTests(unittest.TestCase):
    """F5: records live on an owner-chosen git remote; losing a workstation
    cannot cause a re-call, and primary consumption requires publication."""

    def test_records_are_published_and_a_lost_workstation_never_re_calls(self):
        with IsolatedGit() as git:
            workstation = git.durable_store("workstation")
            provider = FakeProvider()
            first = _extract(provider, workstation)
            self.assertTrue(workstation.is_published(first.terminal_record))
            self.assertTrue(workstation.is_published(first.succeeded_attempt_record))
            self.assertIn(f"streams/{extraction_stream(first.identity)}/000003-TERMINAL.json", git.remote_files())
            # The workstation and its local cache are lost; a fresh clone takes over.
            replacement = git.durable_store("replacement")
            again = _extract(provider, replacement)
            self.assertTrue(again.replayed_terminal)
            self.assertEqual(again.terminal_record, first.terminal_record)
            self.assertEqual(len(provider.calls), 1)

    def test_the_start_of_an_attempt_is_published_before_the_provider_is_called(self):
        with IsolatedGit() as git:
            store = git.durable_store("workstation")
            seen_on_remote = []

            class Probe(FakeProvider):
                def call(self, request):
                    seen_on_remote.append([p for p in git.remote_files() if p.endswith("ATTEMPT_STARTED.json")])
                    return super().call(request)

            _extract(Probe(), store)
            self.assertEqual(len(seen_on_remote[0]), 1)

    def test_primary_consumption_refuses_unpublished_records(self):
        with tempfile.TemporaryDirectory() as directory:
            local = RecordStore(Path(directory))
            outcome = _extract(FakeProvider(), local)
            self.assertIs(outcome.status, ExtractionStatus.SUCCEEDED)
            with self.assertRaises(ValueError):
                derive_validated_extraction(
                    store=local, document_version_id="DOC", document_text=DOCUMENT, prompt=EXTRACTION_PROMPT_003,
                    config=EXTRACTOR_CONFIG_004, require_published=True,
                )
            derived = derive_validated_extraction(
                store=local, document_version_id="DOC", document_text=DOCUMENT, prompt=EXTRACTION_PROMPT_003,
                config=EXTRACTOR_CONFIG_004, require_published=False,
            )
            self.assertFalse(derived.provenance.published)

    def test_an_open_attempt_published_by_another_host_blocks_without_a_call(self):
        with IsolatedGit() as git:
            first_host, second_host = git.durable_store("first"), git.durable_store("second")
            during_call = []

            class Interleaving(FakeProvider):
                def call(self, request):
                    provider = FakeProvider()
                    try:
                        _extract(provider, second_host)
                    except ConcurrentWriterError:
                        during_call.append(len(provider.calls))
                    return super().call(request)

            _extract(Interleaving(), first_host)
            self.assertEqual(during_call, [0])
            replay = _extract(FakeProvider(), second_host)
            self.assertTrue(replay.replayed_terminal)

    def test_a_push_race_between_two_hosts_lets_only_one_call_the_provider(self):
        with IsolatedGit() as git:
            winner_path, loser_path = git.clone("winner"), git.clone("loser")
            winner_published = threading.Event()
            loser_synced = threading.Event()

            class WinnerPublisher(GitPublisher):
                def sync(self):
                    loser_synced.wait(10)
                    super().sync()

                def publish(self, message):
                    super().publish(message)
                    winner_published.set()

            class LoserPublisher(GitPublisher):
                def sync(self):
                    super().sync()
                    loser_synced.set()

                def publish(self, message):
                    winner_published.wait(10)
                    super().publish(message)

            winner = RecordStore(winner_path, publisher=WinnerPublisher(winner_path, branch=BRANCH))
            loser = RecordStore(loser_path, publisher=LoserPublisher(loser_path, branch=BRANCH))
            winner_provider, loser_provider = FakeProvider(), FakeProvider()
            errors = []

            def run_loser():
                try:
                    _extract(loser_provider, loser)
                except ConcurrentWriterError as exc:
                    errors.append(exc)

            thread = threading.Thread(target=run_loser)
            thread.start()
            outcome = _extract(winner_provider, winner)
            thread.join()
            self.assertIs(outcome.status, ExtractionStatus.SUCCEEDED)
            self.assertEqual((len(winner_provider.calls), len(loser_provider.calls)), (1, 0))
            self.assertEqual(len(errors), 1)
            quarantined = list((loser_path / ".locks" / "quarantine").rglob("*ATTEMPT_STARTED.json"))
            self.assertEqual(len(quarantined), 1)  # the losing start is kept as local evidence, never published
            replay = _extract(FakeProvider(), loser)
            self.assertTrue(replay.replayed_terminal)
            started_on_remote = [p for p in git.remote_files() if p.endswith("ATTEMPT_STARTED.json")]
            self.assertEqual(len(started_on_remote), 1)


if __name__ == "__main__":
    unittest.main()

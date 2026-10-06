"""The canonical primary record store (-004): every primary entry point
accepts only clones of the frozen records repository and branch, so no
per-study rule can restart in another remote.

- **Configuration tests** use the real frozen destination, the owner's
  choice `https://github.com/hemu9/investment-engine-corpus-v2-records.git`
  on `study-records`. Git only reads its configuration; nothing is fetched.
- **Operational tests** use `VerifiedPrimary`'s local stand-in for that
  repository, and every other check runs as in production.

All records are invented, and the network is faked under the frozen
transport and the frozen provider's SDK client."""

from __future__ import annotations

import datetime as dt
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from investment_engine.evaluation.corpus_v2 import binding as binding_module
from investment_engine.evaluation.corpus_v2 import extraction as extraction_module
from investment_engine.evaluation.corpus_v2 import preregistration_004 as p4
from investment_engine.evaluation.corpus_v2.acquisition.captures import CaptureKind, acquisition_stream, capture
from investment_engine.evaluation.corpus_v2.acquisition.collector import (
    acquired_case_documents,
    capture_bodies,
    capture_metadata,
    load_slots,
    record_baseline_selection,
    record_slots,
    record_unavailability,
)
from investment_engine.evaluation.corpus_v2.availability import UnavailabilityReason
from investment_engine.evaluation.corpus_v2.binding import PreregistrationBinding
from investment_engine.evaluation.corpus_v2.extraction import (
    EXTRACTION_PROMPT_003,
    EXTRACTOR_CONFIG_004,
    ExtractionStatus,
    content_sha256,
    declare_attempt_abandoned,
    derive_validated_extraction,
    extraction_identity,
    primary_extract_document,
    read_terminal_extraction,
)
from investment_engine.evaluation.corpus_v2.labels import LabelLedger
from investment_engine.evaluation.corpus_v2.nyse_calendar import nyse_trading_calendar
from investment_engine.evaluation.corpus_v2.prices import (
    acquire_primary_prices,
    capture_price_series,
    capture_split_history,
    declare_price_attempt_interrupted,
    price_stream,
    primary_price_bundle,
    record_primary_label_lock,
)
from investment_engine.evaluation.corpus_v2.primary_case import run_primary_case
from investment_engine.evaluation.corpus_v2.records import (
    GitPublisher,
    RecordDestination,
    RecordDestinationError,
    RecordStore,
    require_primary_record_destination,
)

from tests.evaluation.corpus_v2.acquisition_fixtures import FakeEdgarTransport
from tests.evaluation.corpus_v2.fixtures import utc
from tests.evaluation.corpus_v2.git_fixtures import BRANCH, IsolatedGit
from tests.evaluation.corpus_v2.primary_fixtures import T4, NeverPublishes, VerifiedPrimary, frozen_provider_stub, network
from tests.evaluation.corpus_v2.test_primary_path import DOCUMENT, PLAN, items_for, past_filings
from tests.evaluation.corpus_v2.test_primary_prices import LOCKED_AT, PriceProvider

FROZEN = p4.OWNER_CHOICES.durable_record_destination
FROZEN_URL = "https://github.com/hemu9/investment-engine-corpus-v2-records.git"
NOT_FROZEN = "not only the frozen records repository"


def _git(path: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(path), *args], check=True, capture_output=True)


def _claims_frozen(root: Path, url: str = FROZEN_URL) -> RecordDestination:
    return RecordDestination(root=root, remote="origin", fetch_urls=(url,), push_urls=(url,),
                             fetch_refspecs=("+refs/heads/*:refs/remotes/origin/*",), branch="study-records")


class ClaimsFrozenPublisher:
    """Not the frozen GitPublisher: it only says it publishes to the frozen repository."""

    def __init__(self, root: Path, url: str = FROZEN_URL) -> None:
        self.root, self.url = root, url

    def sync(self):
        pass

    def publish(self, message):
        pass

    def published_bytes(self, relative):
        return None

    def destination(self) -> RecordDestination:
        return _claims_frozen(self.root, self.url)


class ClaimsFrozenGitPublisher(GitPublisher):
    def destination(self) -> RecordDestination:
        return _claims_frozen(self._root)


class SubstituteStore(RecordStore):
    pass


class FrozenDestinationAssertionTests(unittest.TestCase):
    """`require_primary_record_destination` against the real frozen destination."""

    def setUp(self):
        self.git = IsolatedGit().__enter__()
        self.addCleanup(self.git.__exit__, None, None, None)

    def store(self, name: str, url: str = FROZEN_URL, *, branch: str = "study-records", config=()) -> RecordStore:
        """A clone configured for `url`: only its configuration is ever read."""
        path = self.git.root / name
        subprocess.run(["git", "init", "-q", "-b", "study-records", str(path)], check=True)
        _git(path, "remote", "add", "origin", url)
        for args in config:
            _git(path, *args)
        return RecordStore(path, publisher=GitPublisher(path, branch=branch))

    def test_the_frozen_repository_and_branch_is_accepted(self):
        self.assertEqual((FROZEN.remote_url, FROZEN.branch), (FROZEN_URL, "study-records"))
        hand_built = PreregistrationBinding(p4.PREREGISTRATION_ID, "a" * 40, "b" * 64, "c" * 64, "d" * 64)
        self.assertEqual(binding_module.frozen_record_destination(hand_built), FROZEN)  # the owner's frozen choice
        for index, url in enumerate((
            FROZEN_URL, FROZEN_URL[: -len(".git")], FROZEN_URL + "/",
            "https://x-access-token:secret-token@github.com/hemu9/investment-engine-corpus-v2-records.git",
        )):
            with self.subTest(url=url.replace("secret-token", "***")):
                destination = require_primary_record_destination(self.store(f"accepted-{index}", url), FROZEN)
                self.assertEqual(destination.branch, "study-records")

    def test_another_repository_is_refused(self):
        for index, url in enumerate((
            "https://github.com/hemu9/investment-engine-corpus-v2-records-copy.git",
            "https://github.com/someone-else/investment-engine-corpus-v2-records.git",
            "https://gitlab.com/hemu9/investment-engine-corpus-v2-records.git",
            "http://github.com/hemu9/investment-engine-corpus-v2-records.git",
            "git@github.com:hemu9/investment-engine-corpus-v2-records.git",
            "ssh://git@github.com/hemu9/investment-engine-corpus-v2-records.git",
            "https://github.com:8443/hemu9/investment-engine-corpus-v2-records.git",
            "https://github.com/hemu9/investment-engine-corpus-v2-records.git/extra",
            str(self.git.remote),
        )):
            with self.subTest(url=url), self.assertRaisesRegex(RecordDestinationError, NOT_FROZEN):
                require_primary_record_destination(self.store(f"refused-{index}", url), FROZEN)
        with tempfile.TemporaryDirectory() as directory, self.assertRaisesRegex(RecordDestinationError, "merely local"):
            require_primary_record_destination(RecordStore(Path(directory)), FROZEN)
        never = RecordStore(self.store("unstated").root, publisher=NeverPublishes())
        with self.assertRaisesRegex(RecordDestinationError, "destination cannot be established"):
            require_primary_record_destination(never, FROZEN)

    def test_another_branch_is_refused(self):
        for branch in ("main", "study-records-copy", "STUDY-RECORDS"):
            with self.subTest(branch=branch), self.assertRaisesRegex(RecordDestinationError, "not the frozen branch"):
                require_primary_record_destination(self.store(f"branch-{branch}", branch=branch), FROZEN)

    def test_a_different_push_or_rewritten_destination_is_refused(self):
        other = "https://github.com/hemu9/elsewhere.git"
        cases = (
            ("a push URL to another repository", (("remote", "set-url", "--push", "origin", other),), "pushes to"),
            ("a second push URL", (("remote", "set-url", "--add", "--push", "origin", FROZEN_URL),
                                   ("remote", "set-url", "--add", "--push", "origin", other)), "pushes to"),
            ("pushInsteadOf rewriting the frozen URL", (("config", f"url.{other}.pushInsteadOf", FROZEN_URL),), "pushes to"),
            ("insteadOf rewriting the frozen URL", (("config", f"url.{other}.insteadOf", FROZEN_URL),), "fetches from"),
            ("a second fetch URL", (("config", "--add", "remote.origin.url", other),), "fetches from"),
            ("a remapped remote-tracking branch", (("config", "--replace-all", "remote.origin.fetch",
                                                     "+refs/heads/other:refs/remotes/origin/study-records"),), "refspec"),
        )
        for index, (name, config, reason) in enumerate(cases):
            with self.subTest(case=name), self.assertRaisesRegex(RecordDestinationError, reason):
                require_primary_record_destination(self.store(f"push-{index}", config=config), FROZEN)

    def test_a_substitute_store_or_publisher_or_another_clone_is_refused(self):
        elsewhere = self.store("elsewhere", "https://github.com/hemu9/elsewhere.git")
        cases = (
            ("an object claiming the frozen destination", RecordStore(elsewhere.root, publisher=ClaimsFrozenPublisher(elsewhere.root)),
             "not the frozen GitPublisher"),
            ("a GitPublisher subclass claiming it", RecordStore(elsewhere.root, publisher=ClaimsFrozenGitPublisher(elsewhere.root,
                                                                                                                   branch="study-records")),
             "not the frozen GitPublisher"),
            ("a RecordStore substitute", SubstituteStore(self.store("substitute").root,
                                                          publisher=GitPublisher(self.store("substitute-git").root, branch="study-records")),
             "never a substitute"),
            ("the frozen repository's publisher on another clone", RecordStore(
                self.git.root / "other-directory", publisher=GitPublisher(self.store("genuine").root, branch="study-records")),
             "different clones"),
        )
        for name, store, reason in cases:
            with self.subTest(case=name), self.assertRaisesRegex(RecordDestinationError, reason):
                require_primary_record_destination(store, FROZEN)

    def test_credentials_never_appear_in_a_refusal(self):
        store = self.store("secret", "https://user:secret-token@github.com/hemu9/elsewhere.git")
        with self.assertRaises(RecordDestinationError) as refused:
            require_primary_record_destination(store, FROZEN)
        self.assertNotIn("secret-token", str(refused.exception))
        self.assertIn("github.com/hemu9/elsewhere.git", str(refused.exception))


class _CanonicalStudy(unittest.TestCase):
    """Operational tests under a verified primary binding and the stand-in canonical repository."""

    @classmethod
    def setUpClass(cls):
        cls.primary = VerifiedPrimary().__enter__()
        cls.addClassCleanup(cls.primary.__exit__, None, None, None)
        cls.binding = cls.primary.binding
        cls.enterClassContext(mock.patch.object(p4, "PREREGISTERED_AT", T4))  # the frozen price plan needs T4
        cls.calendar = nyse_trading_calendar()
        cls.lock = LabelLedger(cls.binding, primary_labeller_id="hemu9").lock(LOCKED_AT)

    def canonical(self, name: str) -> RecordStore:
        return self.primary.durable_store(f"{self._testMethodName}-{name}")

    def second_clone(self, name: str) -> RecordStore:
        return self.primary.durable_store(f"{self._testMethodName}-{name}", fresh=False)

    def other_remote(self, name: str) -> RecordStore:
        """A clone of a new, empty, independent remote."""
        return self.primary.clone(f"{self._testMethodName}-{name}", remote=self.primary.bare_remote(f"{self._testMethodName}-{name}"))

    def copied_remote(self, name: str) -> RecordStore:
        """A clone of another remote holding an exact copy of the canonical history."""
        copy = self.primary.git.root / f"copy-{self._testMethodName}-{name}.git"
        subprocess.run(["git", "clone", "-q", "--bare", str(self.primary.canonical), str(copy)], check=True)
        return self.primary.clone(f"{self._testMethodName}-{name}", remote=copy)


class CanonicalStudyTests(_CanonicalStudy):
    def test_a_second_clone_of_the_frozen_repository_works_and_sees_the_first(self):
        first, second = self.canonical("first"), self.second_clone("second")
        with frozen_provider_stub(items_for) as stub:
            made = primary_extract_document(binding=self.binding, document_text=DOCUMENT, store=first)
            replay = primary_extract_document(binding=self.binding, document_text=DOCUMENT, store=second)
        self.assertEqual((stub.calls, made.status, replay.replayed_terminal), (1, ExtractionStatus.SUCCEEDED, True))
        derived = derive_validated_extraction(store=second, document_version_id="DOC", document_text=DOCUMENT, binding=self.binding)
        self.assertTrue(derived.provenance.primary and derived.provenance.published)
        with network(PriceProvider(self.calendar)) as requested:
            record_primary_label_lock(binding=self.binding, label_lock=self.lock, store=first)
            capture_price_series(binding=self.binding, label_lock=self.lock, store=first, security_id="MSFT")
            with self.assertRaisesRegex(ValueError, "captured once and never re-sampled"):
                capture_price_series(binding=self.binding, label_lock=self.lock, store=second, security_id="MSFT")
        self.assertEqual(len(requested), 1)  # the second clone saw the first clone's capture

    def test_no_substitute_publisher_or_other_clone_can_take_a_provider_call(self):
        canonical = self.canonical("canonical")
        claims = self.other_remote("claims")  # its own clone, claiming the canonical repository and branch
        stand_ins = {
            "an object claiming the canonical destination": RecordStore(
                claims.root, publisher=ClaimsFrozenPublisher(claims.root, url=str(self.primary.canonical))),
            "the canonical publisher on another directory": RecordStore(
                self.primary.git.root / f"{self._testMethodName}-detached", publisher=canonical._publisher),
        }
        for name, store in stand_ins.items():
            with self.subTest(store=name), frozen_provider_stub(items_for) as stub:
                with self.assertRaises(RecordDestinationError):
                    primary_extract_document(binding=self.binding, document_text=DOCUMENT, store=store)
                self.assertEqual(stub.calls, 0)

    def test_copied_identical_records_in_another_remote_are_refused(self):
        canonical = self.canonical("canonical")
        with frozen_provider_stub(items_for), network(PriceProvider(self.calendar)):
            primary_extract_document(binding=self.binding, document_text=DOCUMENT, store=canonical)
            record_primary_label_lock(binding=self.binding, label_lock=self.lock, store=canonical)
            capture_price_series(binding=self.binding, label_lock=self.lock, store=canonical, security_id="MSFT")
        copy = self.copied_remote("copy")
        self.assertEqual(copy.records(price_stream(self.binding, self.lock)), canonical.records(price_stream(self.binding, self.lock)))
        identity = extraction_identity(document_content_sha256=content_sha256(DOCUMENT), prompt=EXTRACTION_PROMPT_003,
                                       config=EXTRACTOR_CONFIG_004)
        operations = {
            "derive_validated_extraction": lambda: derive_validated_extraction(
                store=copy, document_version_id="DOC", document_text=DOCUMENT, binding=self.binding),
            "read_terminal_extraction": lambda: read_terminal_extraction(copy, identity, binding=self.binding),
            "primary_extract_document": lambda: primary_extract_document(binding=self.binding, document_text=DOCUMENT, store=copy),
            "record_primary_label_lock": lambda: record_primary_label_lock(binding=self.binding, label_lock=self.lock, store=copy),
            "primary_price_bundle": lambda: primary_price_bundle(binding=self.binding, label_lock=self.lock, store=copy),
        }
        with frozen_provider_stub(items_for) as stub, network(PriceProvider(self.calendar)) as requested:
            for name, operation in operations.items():
                with self.subTest(operation=name), self.assertRaisesRegex(RecordDestinationError, NOT_FROZEN):
                    operation()
        self.assertEqual((stub.calls, requested), (0, []))

    def test_extraction_cannot_restart_its_attempt_budget_from_another_remote(self):
        canonical = self.canonical("canonical")
        with frozen_provider_stub(lambda text: "not json") as stub, mock.patch.object(extraction_module.time, "sleep"):
            failed = primary_extract_document(binding=self.binding, document_text=DOCUMENT, store=canonical)
        self.assertEqual((failed.status, stub.calls), (ExtractionStatus.EXTRACTION_FAILED, 3))  # the whole budget
        identity = failed.identity
        for store in (self.other_remote("empty"), self.copied_remote("copy")):
            with self.subTest(remote=store.root.name), frozen_provider_stub(items_for) as stub:
                with self.assertRaisesRegex(RecordDestinationError, NOT_FROZEN):
                    primary_extract_document(binding=self.binding, document_text=DOCUMENT, store=store)
                with self.assertRaisesRegex(RecordDestinationError, NOT_FROZEN):
                    declare_attempt_abandoned(store=store, identity=identity, attempt_number=1, operator="hemu9",
                                              evidence="restart elsewhere", binding=self.binding)
                self.assertEqual(stub.calls, 0)
        with frozen_provider_stub(items_for) as stub:
            again = primary_extract_document(binding=self.binding, document_text=DOCUMENT, store=self.second_clone("again"))
        self.assertEqual((again.replayed_terminal, again.status, stub.calls), (True, ExtractionStatus.EXTRACTION_FAILED, 0))

    def test_price_acquisition_cannot_obtain_a_second_capture_by_switching_remotes(self):
        canonical = self.canonical("canonical")
        with network(PriceProvider(self.calendar)):
            record_primary_label_lock(binding=self.binding, label_lock=self.lock, store=canonical)
            capture_price_series(binding=self.binding, label_lock=self.lock, store=canonical, security_id="MSFT")
        wrong_branch = self.primary.clone(f"{self._testMethodName}-branch", remote=self.primary.canonical, branch="prices-again")
        push_elsewhere = self.second_clone("push-elsewhere")
        elsewhere = self.primary.bare_remote(f"{self._testMethodName}-elsewhere")
        _git(push_elsewhere.root, "remote", "set-url", "--push", "origin", str(elsewhere))
        stores = {"an empty remote": self.other_remote("empty"), "a copied remote": self.copied_remote("copy"),
                  "another branch": wrong_branch, "another push URL": push_elsewhere}
        for name, store in stores.items():
            operations = (
                lambda: record_primary_label_lock(binding=self.binding, label_lock=self.lock, store=store),
                lambda: capture_price_series(binding=self.binding, label_lock=self.lock, store=store, security_id="MSFT"),
                lambda: capture_split_history(binding=self.binding, label_lock=self.lock, store=store, security_id="MSFT"),
                lambda: acquire_primary_prices(binding=self.binding, label_lock=self.lock, store=store),
                lambda: declare_price_attempt_interrupted(binding=self.binding, label_lock=self.lock, store=store, security_id="MSFT",
                                                          kind=CaptureKind.PRICE_SERIES, operator="hemu9", evidence="x"),
                lambda: primary_price_bundle(binding=self.binding, label_lock=self.lock, store=store),
            )
            with self.subTest(store=name), network(PriceProvider(self.calendar)) as requested:
                for operation in operations:
                    with self.assertRaises(RecordDestinationError):
                        operation()
                self.assertEqual(requested, [])
        refs = subprocess.run(["git", "--git-dir", str(elsewhere), "for-each-ref"], capture_output=True, text=True, check=True)
        self.assertEqual(refs.stdout, "")  # nothing was ever pushed elsewhere
        with network(PriceProvider(self.calendar)) as requested, self.assertRaisesRegex(ValueError, "captured once"):
            capture_price_series(binding=self.binding, label_lock=self.lock, store=self.second_clone("again"), security_id="MSFT")
        self.assertEqual(requested, [])


class CanonicalAcquisitionTests(_CanonicalStudy):
    def setUp(self):
        self.enterContext(mock.patch.object(p4, "acquisition_plans", lambda: {"ACME": PLAN}))
        self.edgar = FakeEdgarTransport(past_filings(), now=utc(2026, 10, 5))

    def collect(self, store):
        with network(self.edgar.get):
            capture_metadata(binding=self.binding, plan=PLAN, store=store)
            record_slots(binding=self.binding, plan=PLAN, store=store, recorded_at=dt.datetime.now(dt.timezone.utc))
            for slot_number in sorted(load_slots(store, "ACME", self.binding)):
                record_baseline_selection(binding=self.binding, plan=PLAN, store=store, slot_number=slot_number)
            capture_bodies(binding=self.binding, plan=PLAN, store=store)

    def test_acquisition_and_case_processing_cannot_mix_records_from_another_remote(self):
        acquisition = self.canonical("acquisition")
        extractions = self.second_clone("extractions")
        self.collect(acquisition)
        acquired = acquired_case_documents(binding=self.binding, store=acquisition, company_id="ACME", slot_number=1)
        with frozen_provider_stub(items_for):
            for document in (acquired.target.document, *(b.document for b in acquired.baselines)):
                primary_extract_document(binding=self.binding, document_text=document.text, store=extractions)
        copy = self.copied_remote("copy")  # identical acquisition and extraction records, another remote
        empty = self.other_remote("empty")
        mixes = {
            "copied acquisition records": lambda: run_primary_case(binding=self.binding, company_id="ACME", slot_number=1,
                                                                   acquisition_store=copy, extraction_store=extractions),
            "copied extraction records": lambda: run_primary_case(binding=self.binding, company_id="ACME", slot_number=1,
                                                                  acquisition_store=acquisition, extraction_store=copy),
            "documents read from the copy": lambda: acquired_case_documents(binding=self.binding, store=copy, company_id="ACME",
                                                                            slot_number=1),
        }
        for name, operation in mixes.items():
            with self.subTest(mix=name), self.assertRaisesRegex(RecordDestinationError, NOT_FROZEN):
                operation()
        steps = {
            "capture_metadata": lambda: capture_metadata(binding=self.binding, plan=PLAN, store=empty),
            "record_slots": lambda: record_slots(binding=self.binding, plan=PLAN, store=empty, recorded_at=dt.datetime.now(dt.timezone.utc)),
            "record_baseline_selection": lambda: record_baseline_selection(binding=self.binding, plan=PLAN, store=empty, slot_number=1),
            "capture_bodies": lambda: capture_bodies(binding=self.binding, plan=PLAN, store=empty),
            "record_unavailability": lambda: record_unavailability(
                binding=self.binding, store=empty, company_id="ACME", slot_number=1,
                reason=UnavailabilityReason.TEXT_CORRUPT, evidence="x", recorded_at=dt.datetime.now(dt.timezone.utc)),
            "capture": lambda: capture(binding=self.binding, store=empty, stream=acquisition_stream(self.binding, "ACME"),
                                       transport=None, kind=CaptureKind.EDGAR_SUBMISSIONS,
                                       url="https://data.sec.gov/submissions/CIK0001000001.json", purpose="x"),
        }
        with network(self.edgar.get) as requested:
            for name, operation in steps.items():
                with self.subTest(step=name), self.assertRaisesRegex(RecordDestinationError, NOT_FROZEN):
                    operation()
        self.assertEqual(requested, [])
        engine_run = run_primary_case(binding=self.binding, company_id="ACME", slot_number=1, acquisition_store=acquisition,
                                      extraction_store=self.second_clone("case-reader"))  # any clone of the one repository
        self.assertTrue(all(p.primary and p.published for p in engine_run.extraction_provenance))


if __name__ == "__main__":
    unittest.main()

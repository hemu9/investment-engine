"""The frozen processing runtime (-004 F7): the processing manifest, the
separately identified transport, git cleanliness, and refusal of any primary
execution from a changed or dirty implementation. Each test builds its own
temporary git checkout, so the developer's working tree is never consulted."""

from __future__ import annotations

import subprocess
import unittest
from pathlib import Path

from investment_engine.evaluation.corpus_v2.runtime import (
    RuntimeVerificationError,
    attest_runtime,
    processing_manifest,
    transport_manifest,
    verify_runtime,
)

from tests.evaluation.corpus_v2.git_fixtures import IsolatedGit


def make_checkout(root: Path) -> tuple[Path, Path]:
    """A minimal repository whose `src/investment_engine` mimics the real
    layout, committed and clean. Returns (repository root, package root)."""
    package = root / "src" / "investment_engine"
    (package / "evaluation" / "corpus_v2" / "acquisition").mkdir(parents=True)
    (package / "__init__.py").write_text("")
    (package / "engine.py").write_text("RULE = 1\n")
    (package / "evaluation" / "corpus_v2" / "freeze_ledger.json").write_text('{"entries": []}\n')
    (package / "evaluation" / "corpus_v2" / "acquisition" / "transport.py").write_text("UA = 'x'\n")
    (root / ".gitignore").write_text("__pycache__/\n")
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", "frozen"], check=True)
    return root, package


class ManifestTests(unittest.TestCase):
    def test_the_processing_manifest_excludes_the_ledger_transport_and_caches(self):
        with IsolatedGit() as git:
            repository, package = make_checkout(git.root / "checkout")
            files = [path for path, _ in processing_manifest(package).files]
            self.assertEqual(files, ["__init__.py", "engine.py"])
            before = processing_manifest(package).sha256
            (package / "evaluation" / "corpus_v2" / "freeze_ledger.json").write_text('{"entries": [1]}\n')  # ledger appended
            (package / "__pycache__").mkdir()
            (package / "__pycache__" / "engine.cpython-314.pyc").write_bytes(b"\0")
            self.assertEqual(processing_manifest(package).sha256, before)
            transport_before = transport_manifest(package).sha256
            (package / "evaluation" / "corpus_v2" / "acquisition" / "transport.py").write_text("UA = 'y'\n")
            self.assertEqual(processing_manifest(package).sha256, before)  # transport is separately identified
            self.assertNotEqual(transport_manifest(package).sha256, transport_before)
            (package / "engine.py").write_text("RULE = 2\n")
            self.assertNotEqual(processing_manifest(package).sha256, before)  # any processing change is detected

    def test_the_real_package_manifest_covers_the_corpus_v2_code(self):
        files = {path for path, _ in processing_manifest().files}
        self.assertIn("evaluation/corpus_v2/extraction.py", files)
        self.assertIn("evaluation/corpus_v2/acquisition/edgar.py", files)
        self.assertNotIn("evaluation/corpus_v2/acquisition/transport.py", files)
        self.assertNotIn("evaluation/corpus_v2/freeze_ledger.json", files)


class VerificationTests(unittest.TestCase):
    def test_a_clean_frozen_checkout_is_verified_and_attested(self):
        with IsolatedGit() as git:
            repository, package = make_checkout(git.root / "checkout")
            frozen, transport = processing_manifest(package).sha256, transport_manifest(package).sha256
            attestation = verify_runtime(frozen, transport, package_root=package, repository_root=repository)
            self.assertTrue(attestation.is_verified)
            self.assertEqual((attestation.verified_against, attestation.verified_transport_against), (frozen, transport))
            self.assertTrue(attestation.working_tree_clean)
            self.assertEqual(len(attestation.git_head_commit), 40)
            self.assertEqual(len(attestation.git_processing_tree), 40)
            self.assertTrue(attestation.python_version)

    def test_changed_processing_code_is_refused(self):
        with IsolatedGit() as git:
            repository, package = make_checkout(git.root / "checkout")
            frozen, transport = processing_manifest(package).sha256, transport_manifest(package).sha256
            (package / "engine.py").write_text("RULE = 2\n")
            subprocess.run(["git", "-C", str(repository), "commit", "-qam", "changed after the freeze"], check=True)
            with self.assertRaisesRegex(RuntimeVerificationError, "processing implementation .* differs"):
                verify_runtime(frozen, transport, package_root=package, repository_root=repository)

    def test_changed_transport_code_is_refused_even_with_unchanged_processing_code(self):
        with IsolatedGit() as git:
            repository, package = make_checkout(git.root / "checkout")
            frozen, transport = processing_manifest(package).sha256, transport_manifest(package).sha256
            (package / "evaluation" / "corpus_v2" / "acquisition" / "transport.py").write_text("UA = 'changed'\n")
            subprocess.run(["git", "-C", str(repository), "commit", "-qam", "transport changed after the freeze"], check=True)
            self.assertEqual(processing_manifest(package).sha256, frozen)
            with self.assertRaisesRegex(RuntimeVerificationError, "acquisition transport .* differs"):
                verify_runtime(frozen, transport, package_root=package, repository_root=repository)

    def test_a_dirty_working_tree_never_produces_primary_results(self):
        with IsolatedGit() as git:
            repository, package = make_checkout(git.root / "checkout")
            frozen, transport = processing_manifest(package).sha256, transport_manifest(package).sha256
            (package / "scratch.py").write_text("x = 1\n")  # untracked
            with self.assertRaisesRegex(RuntimeVerificationError, "not clean"):
                verify_runtime(frozen, transport, package_root=package, repository_root=repository)
            (package / "scratch.py").unlink()
            (package / "engine.py").write_text("RULE = 1  \n")  # modified, uncommitted
            with self.assertRaisesRegex(RuntimeVerificationError, "not clean"):
                verify_runtime(frozen, transport, package_root=package, repository_root=repository)

    def test_a_non_checkout_is_refused(self):
        with IsolatedGit() as git:
            package = git.root / "plain" / "src" / "investment_engine"
            package.mkdir(parents=True)
            (package / "engine.py").write_text("RULE = 1\n")
            frozen, transport = processing_manifest(package).sha256, transport_manifest(package).sha256
            with self.assertRaisesRegex(RuntimeVerificationError, "git checkout"):
                verify_runtime(frozen, transport, package_root=package, repository_root=git.root / "plain")
            self.assertFalse(attest_runtime(package_root=package, repository_root=git.root / "plain").is_verified)


if __name__ == "__main__":
    unittest.main()

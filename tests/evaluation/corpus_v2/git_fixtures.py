"""Isolated git for the durable-store tests: a temporary bare remote and
clones of it, with the user's global and system git configuration ignored,
so commit signing or hooks on the developer's machine cannot interfere."""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

from investment_engine.evaluation.corpus_v2.records import GitPublisher, RecordStore, init_records_repository

BRANCH = "study-records"

_ENV = {
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "Corpus V2 Test", "GIT_AUTHOR_EMAIL": "corpus-v2-test@example.invalid",
    "GIT_COMMITTER_NAME": "Corpus V2 Test", "GIT_COMMITTER_EMAIL": "corpus-v2-test@example.invalid",
}


class IsolatedGit:
    def __enter__(self) -> "IsolatedGit":
        self._directory = tempfile.TemporaryDirectory()
        self.root = Path(self._directory.name)
        empty_config = self.root / "empty-gitconfig"
        empty_config.write_text("")
        self._saved = {key: os.environ.get(key) for key in (*_ENV, "GIT_CONFIG_GLOBAL")}
        os.environ.update(_ENV)
        os.environ["GIT_CONFIG_GLOBAL"] = str(empty_config)
        self.remote = self.root / "remote.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", BRANCH, str(self.remote)], check=True)
        return self

    def __exit__(self, *exc) -> None:
        for key, value in self._saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        self._directory.cleanup()

    def clone(self, name: str) -> Path:
        path = self.root / name
        init_records_repository(path, remote_url=str(self.remote), branch=BRANCH)
        return path

    def durable_store(self, name: str, **kwargs) -> RecordStore:
        path = self.clone(name)
        return RecordStore(path, publisher=GitPublisher(path, branch=BRANCH), **kwargs)

    def remote_files(self) -> list[str]:
        listing = subprocess.run(
            ["git", "--git-dir", str(self.remote), "ls-tree", "-r", "--name-only", BRANCH],
            capture_output=True, text=True, check=True,
        )
        return [line for line in listing.stdout.splitlines() if line]

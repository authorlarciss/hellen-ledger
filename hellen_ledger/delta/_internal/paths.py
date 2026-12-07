"""Раскладка каталогов хранилища.

Формат — публичный контракт: пути не прячутся внутри конкретного хранилища.
Манифесты — JSON (читаемо, диффится, не нужен TOML-writer).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

SESSIONS_DIRNAME = "sessions"
LOG_FILENAME = "log.jsonl"
MANIFEST_FILENAME = "session.json"
ARTIFACTS_DIRNAME = "artifacts"
LEASE_FILENAME = "lease.json"
STORE_FILENAME = "store.json"
SUMMARIES_DIRNAME = "summaries"


@dataclass(frozen=True, slots=True)
class Layout:
    """Пути хранилища относительно корня."""

    root: Path

    @property
    def store_file(self) -> Path:
        return self.root / STORE_FILENAME

    @property
    def sessions_dir(self) -> Path:
        return self.root / SESSIONS_DIRNAME

    @property
    def summaries_dir(self) -> Path:
        return self.root / SUMMARIES_DIRNAME

    def session_dir(self, session_id: str) -> Path:
        return self.sessions_dir / session_id

    def log_file(self, session_id: str) -> Path:
        return self.session_dir(session_id) / LOG_FILENAME

    def manifest_file(self, session_id: str) -> Path:
        return self.session_dir(session_id) / MANIFEST_FILENAME

    def artifacts_dir(self, session_id: str) -> Path:
        return self.session_dir(session_id) / ARTIFACTS_DIRNAME

    def lease_file(self, session_id: str) -> Path:
        return self.session_dir(session_id) / LEASE_FILENAME


__all__ = [
    "ARTIFACTS_DIRNAME",
    "LEASE_FILENAME",
    "LOG_FILENAME",
    "MANIFEST_FILENAME",
    "SESSIONS_DIRNAME",
    "STORE_FILENAME",
    "SUMMARIES_DIRNAME",
    "Layout",
]

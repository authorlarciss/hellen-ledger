"""Оболочка записи лога: то, что физически лежит в `log.jsonl`.

`payload` интерпретируется по `kind`: известные виды проверяются DTO при
чтении, неизвестные сохраняются как есть. Так формат остаётся
forward-compatible, а не «пропускаем незнакомое».
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from hellen_alphabet.psi.contracts.alpha import Kind

from hellen_ledger.alpha.public.errors import SchemaTooNewError

#: Текущая версия схемы записи. Поднимается при несовместимом изменении.
SCHEMA_VERSION = 1


@dataclass(frozen=True, slots=True)
class LogRecord:
    """Одна строка лога."""

    seq: int
    at: datetime
    kind: Kind
    payload: dict[str, Any] = field(default_factory=dict)
    schema_version: int = SCHEMA_VERSION

    def __post_init__(self) -> None:
        if isinstance(self.schema_version, bool) or not isinstance(self.schema_version, int):
            raise ValueError("record schema_version must be an integer")
        if self.schema_version < 1:
            raise ValueError("record schema_version must be positive")
        if self.schema_version > SCHEMA_VERSION:
            raise SchemaTooNewError(
                f"record schema {self.schema_version} is newer than {SCHEMA_VERSION}"
            )
        if isinstance(self.seq, bool) or not isinstance(self.seq, int) or self.seq < 1:
            raise ValueError("record seq must be a positive integer")
        if self.at.tzinfo is None or self.at.utcoffset() is None:
            raise ValueError("record at must be timezone-aware")
        object.__setattr__(self, "at", self.at.astimezone(UTC))
        if not isinstance(self.kind, Kind):
            object.__setattr__(self, "kind", Kind(self.kind))
        if not isinstance(self.payload, dict):
            raise TypeError("record payload must be an object")
        object.__setattr__(self, "payload", dict(self.payload))


__all__ = ["SCHEMA_VERSION", "LogRecord"]

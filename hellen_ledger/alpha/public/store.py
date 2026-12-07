"""Конфигурация хранилища: `store.json`."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import NewType

from hellen_ledger.alpha.public.errors import SchemaTooNewError

StoreId = NewType("StoreId", str)

#: Версия формата хранилища (не записи).
STORE_SCHEMA_VERSION = 1


@dataclass(frozen=True, slots=True)
class StoreConfig:
    """Манифест хранилища."""

    id: StoreId
    created_at: datetime
    schema_version: int = STORE_SCHEMA_VERSION

    def __post_init__(self) -> None:
        if not str(self.id):
            raise ValueError("store id must be non-empty")
        if self.created_at.tzinfo is None or self.created_at.utcoffset() is None:
            raise ValueError("store created_at must be timezone-aware")
        object.__setattr__(self, "created_at", self.created_at.astimezone(UTC))
        if isinstance(self.schema_version, bool) or not isinstance(self.schema_version, int):
            raise ValueError("store schema_version must be an integer")
        if self.schema_version < 1:
            raise ValueError("store schema_version must be positive")
        if self.schema_version > STORE_SCHEMA_VERSION:
            raise SchemaTooNewError(
                f"store schema {self.schema_version} is newer than {STORE_SCHEMA_VERSION}"
            )


__all__ = ["STORE_SCHEMA_VERSION", "StoreConfig", "StoreId"]

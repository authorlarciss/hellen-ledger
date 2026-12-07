"""Публичный резолвер модуля delta: фабрика файлового хранилища."""

from __future__ import annotations

from pathlib import Path

from hellen_ledger.delta.public.interfaces import ILedgerStore


class LedgerResolver:
    """Фабрика хранилищ летописи."""

    def open_store(self, root: Path | str) -> ILedgerStore:
        """Открыть файловое хранилище в каталоге."""
        # Lazy import: psi не должен тянуть реализацию при импорте контрактов.
        from hellen_ledger.delta._internal.store import FileStore

        return FileStore(Path(root))


__all__ = ["LedgerResolver"]

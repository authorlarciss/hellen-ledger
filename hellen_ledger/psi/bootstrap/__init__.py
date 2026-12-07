"""Сборка летописи и каркасного приложения."""

from __future__ import annotations

from pathlib import Path

from hellen_ledger.psi.application import Application
from hellen_ledger.psi.context import Context
from hellen_ledger.psi.contracts.delta import LedgerResolver
from hellen_ledger.psi.contracts.sigma import LoggingConfig, setup_logging
from hellen_ledger.psi.core import Ledger


def build_ledger(root: Path | str) -> Ledger:
    """Собрать летопись поверх файлового хранилища в `root`."""
    return Ledger(store=LedgerResolver().open_store(root))


def build_application(level: str = "INFO") -> Application:
    """Собрать каркасное приложение: контекст и журналирование."""
    context = Context()
    setup_logging(LoggingConfig(level=level))
    return Application(context)


__all__ = ["build_application", "build_ledger"]

"""Ошибки и проблемы летописи.

Формат/проверки отдают `Problem` значениями; границы исполнения (файлы,
lease) поднимают исключения, потому что продолжать нельзя.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class SchemaTooNewError(ValueError):
    """Запись/хранилище из будущей версии схемы."""


class LogCorruptedError(RuntimeError):
    """Строка лога не разбирается — данные испорчены, а не «пропускаем»."""


class RecordDecodeError(ValueError):
    """Известный вид записи имеет плохой payload."""


class StoreNotInitializedError(RuntimeError):
    """Хранилище ещё не создано."""


class SessionExistsError(RuntimeError):
    """Сессия с таким id уже есть."""


class UnknownSessionError(LookupError):
    """Сессии нет."""


class SessionBusyError(RuntimeError):
    """Сессию уже держит другой клиент."""

    def __init__(self, holder: str, since: str) -> None:
        self.holder = holder
        self.since = since
        super().__init__(f"session is busy: {holder} since {since}")


class LeaseMismatchError(RuntimeError):
    """Операция требует lease, а его нет или он чужой."""


class UnknownSummaryError(LookupError):
    """Выжимки нет."""


class ProblemKind(StrEnum):
    """Вид нарушения инварианта (verify)."""

    SCHEMA_FUTURE = "schema_future"
    SEQ_GAP = "seq_gap"
    DANGLING_SUPERSEDE = "dangling_supersede"
    DYN_WITHOUT_TURN = "dyn_without_turn"
    DYN_MISSING = "dyn_missing"
    DYN_DUPLICATE = "dyn_duplicate"
    DYN_IN_STATIC = "dyn_in_static"
    TURN_ALTERNATION = "turn_alternation"
    PIN_NOT_IN_CONTEXT = "pin_not_in_context"
    EFFECT_WITHOUT_UNDO = "effect_without_undo"
    BAD_PAYLOAD = "bad_payload"
    INDEX_MISMATCH = "index_mismatch"
    STALE_LEASE = "stale_lease"


@dataclass(frozen=True, slots=True)
class Problem:
    """Одно найденное нарушение."""

    kind: ProblemKind
    detail: str

    def __post_init__(self) -> None:
        if not self.detail.strip():
            raise ValueError("problem detail must be non-empty")


__all__ = [
    "LeaseMismatchError",
    "LogCorruptedError",
    "Problem",
    "ProblemKind",
    "RecordDecodeError",
    "SchemaTooNewError",
    "SessionBusyError",
    "SessionExistsError",
    "StoreNotInitializedError",
    "UnknownSessionError",
    "UnknownSummaryError",
]

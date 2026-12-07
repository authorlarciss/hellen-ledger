"""Типизированное чтение записей: известные виды — DTO, неизвестные — raw.

Неизвестный `kind` — не ошибка: запись остаётся в логе и отдаётся как
`LogRecord`. Ошибка возникает только на известном виде с плохим payload.
"""

from __future__ import annotations

from hellen_alphabet.psi.contracts.alpha import Kind

from hellen_ledger.psi.contracts.alpha import (
    DYN,
    EFFECT,
    PIN,
    TURN_KINDS,
    DynTurn,
    Effect,
    LogRecord,
    Pin,
    SessionId,
    Turn,
)
from hellen_ledger.psi.contracts.delta import dyn_from, effect_from, pin_from, turn_from


def turns_from(records: tuple[LogRecord, ...], session_id: SessionId) -> tuple[Turn, ...]:
    """Турны из лога в порядке записи."""
    return tuple(turn_from(record, session_id) for record in records if record.kind in TURN_KINDS)


def dyns_from(records: tuple[LogRecord, ...], session_id: SessionId) -> tuple[DynTurn, ...]:
    """Выжимки турнов из лога в порядке записи."""
    return tuple(dyn_from(record, session_id) for record in records if record.kind == DYN)


def pins_from(records: tuple[LogRecord, ...], session_id: SessionId) -> tuple[Pin, ...]:
    """Пины из лога в порядке записи."""
    return tuple(pin_from(record, session_id) for record in records if record.kind == PIN)


def effects_from(records: tuple[LogRecord, ...], session_id: SessionId) -> tuple[Effect, ...]:
    """Эффекты из лога в порядке записи."""
    return tuple(effect_from(record, session_id) for record in records if record.kind == EFFECT)


def decode_record(record: LogRecord, session_id: SessionId) -> Turn | DynTurn | Pin | Effect | None:
    """Типизированное значение записи или `None` для неизвестного вида."""
    if record.kind in TURN_KINDS:
        return turn_from(record, session_id)
    if record.kind == DYN:
        return dyn_from(record, session_id)
    if record.kind == PIN:
        return pin_from(record, session_id)
    if record.kind == EFFECT:
        return effect_from(record, session_id)
    return None


def kind_name(kind: Kind) -> str:
    """Строковое имя вида (для отчётов)."""
    return str(kind)


__all__ = [
    "decode_record",
    "dyns_from",
    "effects_from",
    "kind_name",
    "pins_from",
    "turns_from",
]

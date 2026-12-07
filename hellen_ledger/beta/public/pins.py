"""Активные пины: `supersedes` отменяет запись, не переписывая лог."""

from __future__ import annotations

from hellen_ledger.beta.public.records import pins_from
from hellen_ledger.psi.contracts.alpha import LogRecord, Pin, SessionId


def active_pins(records: tuple[LogRecord, ...], session_id: SessionId) -> tuple[Pin, ...]:
    """Пины, которые не перекрыты более новой записью, в порядке лога."""
    pins = pins_from(records, session_id)
    superseded = {str(pin.supersedes) for pin in pins if pin.supersedes is not None}
    return tuple(pin for pin in pins if str(pin.id) not in superseded)


__all__ = ["active_pins"]

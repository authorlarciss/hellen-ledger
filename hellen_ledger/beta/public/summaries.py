"""Выжимки турнов: активная версия и 1:1 с турном."""

from __future__ import annotations

from hellen_ledger.beta.public.records import dyns_from
from hellen_ledger.psi.contracts.alpha import DynTurn, LogRecord, SessionId, TurnId

#: Предел агентской выжимки.
MAX_AGENT_SUMMARY = 800


def active_dyn(records: tuple[LogRecord, ...], session_id: SessionId) -> tuple[DynTurn, ...]:
    """Выжимки, которые не перекрыты более новой записью, в порядке лога."""
    dyns = dyns_from(records, session_id)
    superseded = {str(dyn.supersedes) for dyn in dyns if dyn.supersedes is not None}
    return tuple(dyn for dyn in dyns if str(dyn.id) not in superseded)


def dyn_for_turn(
    records: tuple[LogRecord, ...], session_id: SessionId, turn_id: TurnId
) -> DynTurn | None:
    """Активная выжимка конкретного турна или `None`."""
    for dyn in active_dyn(records, session_id):
        if dyn.static_turn_id == turn_id:
            return dyn
    return None


__all__ = ["MAX_AGENT_SUMMARY", "active_dyn", "dyn_for_turn"]

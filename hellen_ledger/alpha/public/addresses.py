"""Адреса летописи: `hellen://ledger/<type>/<id>`."""

from __future__ import annotations

from hellen_alphabet.psi.contracts.alpha import Address

from hellen_ledger.alpha.public.ids import SessionId, SummaryId, TurnId

LEDGER_AUTHORITY = "ledger"


def session_address(session_id: SessionId) -> Address:
    """Адрес сессии."""
    return Address(authority=LEDGER_AUTHORITY, type="session", id=str(session_id))


def turn_address(turn_id: TurnId) -> Address:
    """Адрес турна."""
    return Address(authority=LEDGER_AUTHORITY, type="turn", id=str(turn_id))


def summary_address(summary_id: SummaryId) -> Address:
    """Адрес выжимки диапазона."""
    return Address(authority=LEDGER_AUTHORITY, type="summary", id=str(summary_id))


__all__ = ["LEDGER_AUTHORITY", "session_address", "summary_address", "turn_address"]

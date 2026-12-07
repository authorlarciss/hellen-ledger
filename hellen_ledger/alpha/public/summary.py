"""Выжимка диапазона: артефакт вне сессии."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from hellen_alphabet.psi.contracts.alpha import Address

from hellen_ledger.alpha.public.addresses import summary_address
from hellen_ledger.alpha.public.ids import SessionId, SummaryId, TurnId
from hellen_ledger.alpha.public.session import ContextMode


@dataclass(frozen=True, slots=True)
class Snapshot:
    """Зафиксированное состояние линии, по которому сделана выжимка."""

    line_hash: str
    context_mode: ContextMode
    tip: TurnId | None = None
    frame_id: str | None = None

    def __post_init__(self) -> None:
        if not self.line_hash.strip():
            raise ValueError("snapshot line_hash must be non-empty")
        if not isinstance(self.context_mode, ContextMode):
            object.__setattr__(self, "context_mode", ContextMode(self.context_mode))


@dataclass(frozen=True, slots=True)
class Summary:
    """Выжимка выбранных сообщений, живущая отдельно от сессий."""

    id: SummaryId
    text: str
    turns: tuple[TurnId, ...]
    snapshot: Snapshot
    source_session: SessionId
    created_at: datetime
    ratio: float | None = None
    orphaned: bool = False

    def __post_init__(self) -> None:
        if not str(self.id) or not str(self.source_session):
            raise ValueError("summary id and source_session must be non-empty")
        if not self.text.strip():
            raise ValueError("summary text must be non-empty")
        if not self.turns:
            raise ValueError("summary turns must be non-empty")
        if len(set(self.turns)) != len(self.turns):
            raise ValueError("summary turns must be unique")
        if self.created_at.tzinfo is None or self.created_at.utcoffset() is None:
            raise ValueError("summary created_at must be timezone-aware")
        object.__setattr__(self, "created_at", self.created_at.astimezone(UTC))
        if self.ratio is not None and not 0 < self.ratio <= 1:
            raise ValueError("summary ratio must be in (0, 1]")
        object.__setattr__(self, "turns", tuple(self.turns))

    @property
    def address(self) -> Address:
        """Адрес выжимки."""
        return summary_address(self.id)


__all__ = ["Snapshot", "Summary"]

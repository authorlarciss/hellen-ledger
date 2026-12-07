"""Выжимка турна (динамический слой)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum

from hellen_ledger.alpha.public.ids import DynId, SessionId, TurnId


class DynAuthor(StrEnum):
    """Кто написал выжимку: агент или механическое заполнение."""

    AGENT = "agent"
    FALLBACK = "fallback"


@dataclass(frozen=True, slots=True)
class DynTurn:
    """Агентская выжимка одного участка лога."""

    id: DynId
    session_id: SessionId
    static_turn_id: TurnId
    covers_from: int
    covers_to: int
    text: str
    author: DynAuthor
    created_at: datetime
    supersedes: DynId | None = None
    dyn_parent: DynId | None = None

    def __post_init__(self) -> None:
        for name, value in (
            ("id", self.id),
            ("session_id", self.session_id),
            ("static_turn_id", self.static_turn_id),
        ):
            if not str(value):
                raise ValueError(f"dyn {name} must be non-empty")
        if not self.text.strip():
            raise ValueError("dyn text must be non-empty")
        if self.created_at.tzinfo is None or self.created_at.utcoffset() is None:
            raise ValueError("dyn created_at must be timezone-aware")
        object.__setattr__(self, "created_at", self.created_at.astimezone(UTC))
        if not isinstance(self.author, DynAuthor):
            object.__setattr__(self, "author", DynAuthor(self.author))
        for name, position in (
            ("covers_from", self.covers_from),
            ("covers_to", self.covers_to),
        ):
            if isinstance(position, bool) or not isinstance(position, int) or position < 0:
                raise ValueError(f"dyn {name} must be a non-negative integer")
        if self.covers_to < self.covers_from:
            raise ValueError("dyn covers_to must be >= covers_from")
        if self.supersedes == self.id:
            raise ValueError("dyn turn cannot supersede itself")


__all__ = ["DynAuthor", "DynTurn"]

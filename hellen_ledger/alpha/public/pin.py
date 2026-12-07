"""Пин: непреходящий факт сессии."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum

from hellen_ledger.alpha.public.ids import PinId, SessionId


class PinAuthor(StrEnum):
    """Кто добавил пин."""

    USER = "user"
    AGENT = "agent"


@dataclass(frozen=True, slots=True)
class Pin:
    """Одна запись пина; отмена — новая запись с `supersedes`."""

    id: PinId
    session_id: SessionId
    text: str
    created_at: datetime
    author: PinAuthor = PinAuthor.USER
    supersedes: PinId | None = None

    def __post_init__(self) -> None:
        if not str(self.id) or not str(self.session_id):
            raise ValueError("pin id and session_id must be non-empty")
        if not self.text.strip():
            raise ValueError("pin text must be non-empty")
        if self.created_at.tzinfo is None or self.created_at.utcoffset() is None:
            raise ValueError("pin created_at must be timezone-aware")
        object.__setattr__(self, "created_at", self.created_at.astimezone(UTC))
        if not isinstance(self.author, PinAuthor):
            object.__setattr__(self, "author", PinAuthor(self.author))
        if self.supersedes == self.id:
            raise ValueError("pin cannot supersede itself")


__all__ = ["Pin", "PinAuthor"]

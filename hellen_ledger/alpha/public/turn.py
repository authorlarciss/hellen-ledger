"""Турн: один промпт или один ответ; узел графа сессии."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum

from hellen_alphabet.psi.contracts.alpha import Address

from hellen_ledger.alpha.public.addresses import turn_address
from hellen_ledger.alpha.public.ids import SessionId, TurnId


class TurnAuthor(StrEnum):
    """Кто автор турна."""

    USER = "user"
    AGENT = "agent"


@dataclass(frozen=True, slots=True)
class Turn:
    """Запись турна.

    `frame_id` есть только у ответа агента: он фиксирует, из какого
    контекста получен ответ. У промпта пользователя его быть не может.
    """

    id: TurnId
    session_id: SessionId
    author: TurnAuthor
    text: str
    created_at: datetime
    parent_id: TurnId | None = None
    branch: int = 0
    frame_id: str | None = None

    def __post_init__(self) -> None:
        if not str(self.id):
            raise ValueError("turn id must be non-empty")
        if not str(self.session_id):
            raise ValueError("turn session_id must be non-empty")
        if not self.text.strip():
            raise ValueError("turn text must be non-empty")
        if self.created_at.tzinfo is None or self.created_at.utcoffset() is None:
            raise ValueError("turn created_at must be timezone-aware")
        object.__setattr__(self, "created_at", self.created_at.astimezone(UTC))
        if not isinstance(self.author, TurnAuthor):
            object.__setattr__(self, "author", TurnAuthor(self.author))
        if self.parent_id == self.id:
            raise ValueError("turn cannot be its own parent")
        if isinstance(self.branch, bool) or not isinstance(self.branch, int) or self.branch < 0:
            raise ValueError("turn branch must be a non-negative integer")
        if self.author is TurnAuthor.AGENT and self.frame_id is None:
            raise ValueError("agent turn requires frame_id")
        if self.author is TurnAuthor.USER and self.frame_id is not None:
            raise ValueError("user turn cannot carry frame_id")

    @property
    def address(self) -> Address:
        """Адрес турна."""
        return turn_address(self.id)


__all__ = ["Turn", "TurnAuthor"]

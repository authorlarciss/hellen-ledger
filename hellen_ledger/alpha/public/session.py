"""Сессия и её манифест."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum

from hellen_alphabet.psi.contracts.alpha import Address

from hellen_ledger.alpha.public.addresses import session_address
from hellen_ledger.alpha.public.ids import SessionId


class ContextMode(StrEnum):
    """Режим контекста, выбранный при создании сессии."""

    DYNAMIC = "dynamic"
    STATIC = "static"


@dataclass(frozen=True, slots=True)
class Budget:
    """Пределы, после которых сессия требует ротации."""

    turns: int | None = None
    tokens_in: int | None = None
    minutes: int | None = None

    def __post_init__(self) -> None:
        for name, value in (
            ("turns", self.turns),
            ("tokens_in", self.tokens_in),
            ("minutes", self.minutes),
        ):
            if value is not None and (
                isinstance(value, bool) or not isinstance(value, int) or value < 1
            ):
                raise ValueError(f"budget.{name} must be a positive integer or None")


@dataclass(frozen=True, slots=True)
class Session:
    """Манифест сессии: что это за работа и в каких рамках."""

    id: SessionId
    role: str
    cwd: str
    created_at: datetime
    project: str | None = None
    context_mode: ContextMode = ContextMode.DYNAMIC
    parent_session: SessionId | None = None
    budget: Budget | None = None
    #: Ревизия объекта роли на момент создания сессии; адрес роли — в `role`.
    role_rev: int | None = None

    def __post_init__(self) -> None:
        if not str(self.id):
            raise ValueError("session id must be non-empty")
        if not self.role.strip():
            raise ValueError("session role must be non-empty")
        if not self.cwd.strip():
            raise ValueError("session cwd must be non-empty")
        if self.created_at.tzinfo is None or self.created_at.utcoffset() is None:
            raise ValueError("session created_at must be timezone-aware")
        object.__setattr__(self, "created_at", self.created_at.astimezone(UTC))
        if not isinstance(self.context_mode, ContextMode):
            object.__setattr__(self, "context_mode", ContextMode(self.context_mode))
        if self.context_mode is ContextMode.STATIC and self.parent_session is not None:
            raise ValueError("static session cannot inherit another session")
        if self.role_rev is not None and (
            isinstance(self.role_rev, bool)
            or not isinstance(self.role_rev, int)
            or self.role_rev < 0
        ):
            raise ValueError("session role_rev must be a non-negative integer or None")

    @property
    def address(self) -> Address:
        """Адрес сессии."""
        return session_address(self.id)


__all__ = ["Budget", "ContextMode", "Session"]

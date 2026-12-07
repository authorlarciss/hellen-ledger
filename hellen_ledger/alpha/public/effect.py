"""Эффект: изменение мира, независимое от контекста."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum

from hellen_ledger.alpha.public.ids import EffectId, SessionId


class EffectKind(StrEnum):
    """Что именно изменилось в мире."""

    WRITE = "write"
    DELETE = "delete"
    EXEC = "exec"


@dataclass(frozen=True, slots=True)
class Effect:
    """Запись эффекта; состояние выводится, не хранится."""

    id: EffectId
    session_id: SessionId
    kind: EffectKind
    path: str
    created_at: datetime
    hash: str | None = None
    undo_ref: str | None = None
    irreversible: bool = False

    def __post_init__(self) -> None:
        if not str(self.id) or not str(self.session_id):
            raise ValueError("effect id and session_id must be non-empty")
        if not self.path.strip():
            raise ValueError("effect path must be non-empty")
        if self.created_at.tzinfo is None or self.created_at.utcoffset() is None:
            raise ValueError("effect created_at must be timezone-aware")
        object.__setattr__(self, "created_at", self.created_at.astimezone(UTC))
        if not isinstance(self.kind, EffectKind):
            object.__setattr__(self, "kind", EffectKind(self.kind))
        if self.irreversible and self.undo_ref is not None:
            raise ValueError("irreversible effect cannot carry undo_ref")
        if self.kind is EffectKind.WRITE and self.undo_ref is None and not self.irreversible:
            raise ValueError("write effect requires undo_ref or irreversible=True")


__all__ = ["Effect", "EffectKind"]

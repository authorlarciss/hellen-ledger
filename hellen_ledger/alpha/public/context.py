"""Результат сборки контекста."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Assembled:
    """Готовый промпт и его отпечаток."""

    prompt: str
    frame_id: str

    def __post_init__(self) -> None:
        if not self.prompt:
            raise ValueError("assembled prompt must be non-empty")
        if not self.frame_id.strip():
            raise ValueError("assembled frame_id must be non-empty")


__all__ = ["Assembled"]

"""Правила турнов: какая ветка следующая."""

from __future__ import annotations

from collections.abc import Sequence

from hellen_ledger.psi.contracts.alpha import Turn, TurnId


def next_branch(turns: Sequence[Turn], parent_id: TurnId | None) -> int:
    """Следующий свободный `branch` среди детей `parent_id`."""
    siblings = [turn.branch for turn in turns if turn.parent_id == parent_id]
    return max(siblings, default=-1) + 1


__all__ = ["next_branch"]

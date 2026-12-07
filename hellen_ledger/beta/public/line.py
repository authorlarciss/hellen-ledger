"""Линия состояния: граф турнов, линейный в каждый момент времени."""

from __future__ import annotations

from collections.abc import Sequence

from hellen_ledger.psi.contracts.alpha import Turn, TurnAuthor, TurnId

#: Длина механической выжимки.
FALLBACK_LIMIT = 400


def _children(turns: Sequence[Turn]) -> dict[TurnId | None, list[Turn]]:
    children: dict[TurnId | None, list[Turn]] = {}
    for turn in turns:
        children.setdefault(turn.parent_id, []).append(turn)
    for siblings in children.values():
        siblings.sort(key=lambda item: item.branch)
    return children


def line(turns: Sequence[Turn], *, tip: TurnId | None = None) -> tuple[Turn, ...]:
    """Путь от корня до `tip`; без `tip` — до последнего листа."""
    if not turns:
        return ()
    by_id = {turn.id: turn for turn in turns}
    if tip is not None:
        if tip not in by_id:
            raise KeyError(tip)
        leaf = by_id[tip]
    else:
        children = _children(turns)
        leaves = [turn for turn in turns if turn.id not in children]
        leaf = max(leaves, key=lambda item: (item.created_at, item.branch))

    path: list[Turn] = []
    current: Turn | None = leaf
    while current is not None:
        path.append(current)
        current = by_id.get(current.parent_id) if current.parent_id is not None else None
    path.reverse()
    return tuple(path)


def position(turn: Turn, index: int) -> str:
    """`5u`, `6a`, у регенерации `6a.1` — позиция в линии плюс ветка."""
    suffix = "u" if turn.author is TurnAuthor.USER else "a"
    base = f"{index}{suffix}"
    return base if turn.branch == 0 else f"{base}.{turn.branch}"


def mechanical_excerpt(text: str, limit: int = FALLBACK_LIMIT) -> str:
    """Механическая выжимка: голова и хвост, без обращения к модели."""
    stripped = " ".join(text.split())
    if len(stripped) <= limit:
        return stripped
    head = limit * 3 // 5
    tail = limit - head - 1
    return f"{stripped[:head]}…{stripped[-tail:]}"


__all__ = ["FALLBACK_LIMIT", "line", "mechanical_excerpt", "position"]

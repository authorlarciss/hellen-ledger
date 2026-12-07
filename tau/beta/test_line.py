"""tau/beta: линия турнов и механическая выжимка."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from hellen_ledger.psi.contracts.alpha import SessionId, Turn, TurnAuthor, TurnId
from hellen_ledger.psi.contracts.beta import FALLBACK_LIMIT, line, mechanical_excerpt, position

NOW = datetime(2026, 1, 1, tzinfo=UTC)
SESSION = SessionId("s-1")


def turn(
    turn_id: str,
    author: TurnAuthor,
    *,
    parent: str | None = None,
    branch: int = 0,
    offset: int = 0,
) -> Turn:
    return Turn(
        id=TurnId(turn_id),
        session_id=SESSION,
        author=author,
        text=turn_id,
        parent_id=None if parent is None else TurnId(parent),
        branch=branch,
        frame_id="frame" if author is TurnAuthor.AGENT else None,
        created_at=NOW + timedelta(seconds=offset),
    )


TURNS = (
    turn("t1", TurnAuthor.USER, offset=0),
    turn("t2", TurnAuthor.AGENT, parent="t1", offset=1),
    turn("t3", TurnAuthor.USER, parent="t1", branch=1, offset=2),
    turn("t4", TurnAuthor.AGENT, parent="t3", offset=3),
)


def test_line_by_tip() -> None:
    assert [item.id for item in line(TURNS, tip=TurnId("t2"))] == ["t1", "t2"]
    assert [item.id for item in line(TURNS, tip=TurnId("t4"))] == ["t1", "t3", "t4"]
    assert [item.id for item in line(TURNS)] == ["t1", "t3", "t4"]
    assert line(()) == ()


def test_line_unknown_tip() -> None:
    with pytest.raises(KeyError):
        line(TURNS, tip=TurnId("missing"))


def test_position() -> None:
    assert position(TURNS[0], 1) == "1u"
    assert position(TURNS[1], 2) == "2a"
    assert position(TURNS[2], 2) == "2u.1"


def test_mechanical_excerpt() -> None:
    assert mechanical_excerpt("  hello   world  ") == "hello world"
    long = "x" * (FALLBACK_LIMIT * 2)
    excerpt = mechanical_excerpt(long)
    assert len(excerpt) <= FALLBACK_LIMIT + 1
    assert excerpt.startswith("x") and excerpt.endswith("x")

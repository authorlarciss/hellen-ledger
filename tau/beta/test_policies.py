"""tau/beta: активные пины/выжимки, ветки и verify."""

from __future__ import annotations

from datetime import UTC, datetime

from hellen_alphabet.psi.contracts.alpha import Kind

from hellen_ledger.psi.contracts.alpha import (
    DYN,
    PIN,
    ContextMode,
    DynAuthor,
    DynId,
    DynTurn,
    LogRecord,
    Pin,
    PinAuthor,
    PinId,
    ProblemKind,
    Session,
    SessionId,
    Turn,
    TurnAuthor,
    TurnId,
)
from hellen_ledger.psi.contracts.beta import (
    active_dyn,
    active_pins,
    next_branch,
    verify,
)
from hellen_ledger.psi.contracts.delta import dyn_payload, pin_payload, turn_payload

NOW = datetime(2026, 1, 1, tzinfo=UTC)
SESSION = SessionId("s-1")


def session(mode: ContextMode = ContextMode.DYNAMIC) -> Session:
    return Session(
        id=SESSION,
        role="dev",
        cwd="/work",
        context_mode=mode,
        created_at=NOW,
    )


def turn(turn_id: str, parent: str | None = None, branch: int = 0) -> Turn:
    return Turn(
        id=TurnId(turn_id),
        session_id=SESSION,
        author=TurnAuthor.USER,
        text=turn_id,
        parent_id=None if parent is None else TurnId(parent),
        branch=branch,
        created_at=NOW,
    )


def dyn(dyn_id: str, turn_id: str, *, supersedes: str | None = None) -> DynTurn:
    return DynTurn(
        id=DynId(dyn_id),
        session_id=SESSION,
        static_turn_id=TurnId(turn_id),
        covers_from=1,
        covers_to=1,
        text=dyn_id,
        author=DynAuthor.FALLBACK,
        supersedes=None if supersedes is None else DynId(supersedes),
        created_at=NOW,
    )


def pin(pin_id: str, *, supersedes: str | None = None) -> Pin:
    return Pin(
        id=PinId(pin_id),
        session_id=SESSION,
        text=pin_id,
        author=PinAuthor.USER,
        supersedes=None if supersedes is None else PinId(supersedes),
        created_at=NOW,
    )


def record(seq: int, kind: Kind, payload: dict[str, object]) -> LogRecord:
    return LogRecord(seq=seq, at=NOW, kind=kind, payload=payload)


def test_next_branch() -> None:
    turns = (turn("t1"), turn("t2", "t1"), turn("t3", "t1", branch=1))
    assert next_branch(turns, None) == 1
    assert next_branch(turns, TurnId("t1")) == 2


def test_active_pins_and_dyn() -> None:
    records = (
        record(1, PIN, pin_payload(pin("p1"))),
        record(2, PIN, pin_payload(pin("p2", supersedes="p1"))),
        record(3, DYN, dyn_payload(dyn("d1", "t1"))),
        record(4, DYN, dyn_payload(dyn("d2", "t1", supersedes="d1"))),
    )
    assert [item.id for item in active_pins(records, SESSION)] == [PinId("p2")]
    assert [item.id for item in active_dyn(records, SESSION)] == [DynId("d2")]


def test_verify_dynamic_is_green() -> None:
    records = (
        record(1, Kind("turn_user"), turn_payload(turn("t1"))),
        record(2, DYN, dyn_payload(dyn("d1", "t1"))),
    )
    assert verify(records, session()) == ()


def test_verify_seq_gap() -> None:
    records = (record(2, Kind("turn_user"), turn_payload(turn("t1"))),)
    problems = verify(records, session())
    assert ProblemKind.SEQ_GAP in {problem.kind for problem in problems}


def test_verify_dyn_missing_and_duplicate() -> None:
    records: tuple[LogRecord, ...] = (record(1, Kind("turn_user"), turn_payload(turn("t1"))),)
    problems = verify(records, session())
    assert ProblemKind.DYN_MISSING in {problem.kind for problem in problems}

    records = (
        record(1, Kind("turn_user"), turn_payload(turn("t1"))),
        record(2, DYN, dyn_payload(dyn("d1", "t1"))),
        record(3, DYN, dyn_payload(dyn("d2", "t1"))),
    )
    problems = verify(records, session())
    assert ProblemKind.DYN_DUPLICATE in {problem.kind for problem in problems}


def test_verify_static_has_no_dyn() -> None:
    records = (
        record(1, Kind("turn_user"), turn_payload(turn("t1"))),
        record(2, DYN, dyn_payload(dyn("d1", "t1"))),
    )
    problems = verify(records, session(ContextMode.STATIC))
    assert ProblemKind.DYN_IN_STATIC in {problem.kind for problem in problems}


def test_verify_dangling_supersede_and_bad_payload() -> None:
    records = (
        record(1, PIN, pin_payload(pin("p1", supersedes="missing"))),
        record(2, Kind("turn_user"), {}),
    )
    problems = verify(records, session())
    kinds = {problem.kind for problem in problems}
    assert ProblemKind.DANGLING_SUPERSEDE in kinds
    assert ProblemKind.BAD_PAYLOAD in kinds

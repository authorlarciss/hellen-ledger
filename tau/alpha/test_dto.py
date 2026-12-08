"""tau/alpha: DTO формата летописи и открытый kind."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from hellen_alphabet.psi.contracts.alpha import Address, Kind

from hellen_ledger.psi.contracts.alpha import (
    SESSION_CREATED,
    Budget,
    ClientId,
    ContextMode,
    Effect,
    EffectId,
    EffectKind,
    Lease,
    LogRecord,
    Pin,
    PinAuthor,
    PinId,
    Problem,
    ProblemKind,
    SchemaTooNewError,
    Session,
    SessionBusyError,
    SessionId,
    Snapshot,
    Summary,
    SummaryId,
    Turn,
    TurnAuthor,
    TurnId,
    is_builtin,
    session_address,
    summary_address,
    turn_address,
)

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def session(session_id: str = "s-1", mode: ContextMode = ContextMode.DYNAMIC) -> Session:
    return Session(
        id=SessionId(session_id),
        role="dev",
        cwd="/work",
        context_mode=mode,
        created_at=NOW,
        budget=Budget(turns=10),
        role_rev=3,
    )


def test_open_kind() -> None:
    record = LogRecord(seq=1, at=NOW, kind=Kind("custom_future_kind"), payload={"x": 1})
    assert record.kind == "custom_future_kind"
    assert not is_builtin(record.kind)
    assert is_builtin(SESSION_CREATED)


def test_unknown_kind_is_not_an_error() -> None:
    record = LogRecord(seq=1, at=NOW, kind="new_kind", payload={})  # type: ignore[arg-type]
    assert isinstance(record.kind, Kind)


def test_record_validation() -> None:
    with pytest.raises(SchemaTooNewError):
        LogRecord(seq=1, at=NOW, kind=Kind("x"), payload={}, schema_version=2)
    with pytest.raises(ValueError):
        LogRecord(seq=0, at=NOW, kind=Kind("x"), payload={})
    with pytest.raises(ValueError):
        LogRecord(seq=1, at=datetime(2026, 1, 1), kind=Kind("x"), payload={})


def test_addresses() -> None:
    assert session_address(SessionId("s-1")) == Address.parse("hellen://ledger/session/s-1")
    assert turn_address(TurnId("t-1")) == Address.parse("hellen://ledger/turn/t-1")
    assert summary_address(SummaryId("sum-1")) == Address.parse("hellen://ledger/summary/sum-1")


def test_session_static_cannot_inherit() -> None:
    with pytest.raises(ValueError, match="static"):
        Session(
            id=SessionId("s"),
            role="dev",
            cwd="/work",
            context_mode=ContextMode.STATIC,
            parent_session=SessionId("parent"),
            created_at=NOW,
        )


def test_budget_validation() -> None:
    assert Budget(turns=1).turns == 1
    with pytest.raises(ValueError):
        Budget(turns=0)


def test_role_rev_validation() -> None:
    assert session().role_rev == 3
    with pytest.raises(ValueError):
        Session(
            id=SessionId("s"),
            role="hellen://axis/entity/role-dev",
            cwd="/work",
            created_at=NOW,
            role_rev=-1,
        )


def test_turn_author_rules() -> None:
    user = Turn(
        id=TurnId("t-1"),
        session_id=SessionId("s-1"),
        author=TurnAuthor.USER,
        text="hi",
        created_at=NOW,
    )
    assert user.frame_id is None
    with pytest.raises(ValueError, match="frame_id"):
        Turn(
            id=TurnId("t-2"),
            session_id=SessionId("s-1"),
            author=TurnAuthor.AGENT,
            text="hi",
            created_at=NOW,
        )
    with pytest.raises(ValueError, match="frame_id"):
        Turn(
            id=TurnId("t-3"),
            session_id=SessionId("s-1"),
            author=TurnAuthor.USER,
            text="hi",
            frame_id="f",
            created_at=NOW,
        )


def test_effect_write_needs_undo() -> None:
    with pytest.raises(ValueError, match="undo_ref"):
        Effect(
            id=EffectId("e-1"),
            session_id=SessionId("s-1"),
            kind=EffectKind.WRITE,
            path="/x",
            created_at=NOW,
        )
    effect = Effect(
        id=EffectId("e-2"),
        session_id=SessionId("s-1"),
        kind=EffectKind.WRITE,
        path="/x",
        undo_ref="commit:abc",
        created_at=NOW,
    )
    assert effect.undo_ref == "commit:abc"


def test_pin_and_problem() -> None:
    pin = Pin(
        id=PinId("p-1"),
        session_id=SessionId("s-1"),
        text="remember",
        author=PinAuthor.USER,
        created_at=NOW,
    )
    assert pin.author is PinAuthor.USER
    with pytest.raises(ValueError):
        Problem(kind=ProblemKind.BAD_PAYLOAD, detail=" ")


def test_lease_expiry_and_busy() -> None:
    lease = Lease(
        client_id=ClientId("c-1"),
        host="host",
        pid=1,
        acquired_at=NOW,
        heartbeat_at=NOW,
        ttl_seconds=10,
    )
    assert not lease.expired(NOW + timedelta(seconds=5))
    assert lease.expired(NOW + timedelta(seconds=20))
    error = SessionBusyError("c-1", NOW.isoformat())
    assert error.holder == "c-1"


def test_summary_roundtrip_validation() -> None:
    summary = Summary(
        id=SummaryId("sum-1"),
        text="short",
        turns=(TurnId("t-1"),),
        snapshot=Snapshot(line_hash="abc", context_mode=ContextMode.DYNAMIC),
        source_session=SessionId("s-1"),
        created_at=NOW,
        ratio=0.5,
    )
    assert summary.address == summary_address(SummaryId("sum-1"))
    with pytest.raises(ValueError):
        Summary(
            id=SummaryId("sum-2"),
            text="x",
            turns=(),
            snapshot=Snapshot(line_hash="abc", context_mode=ContextMode.DYNAMIC),
            source_session=SessionId("s-1"),
            created_at=NOW,
        )

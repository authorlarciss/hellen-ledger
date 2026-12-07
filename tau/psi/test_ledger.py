"""tau/psi: фасад летописи — сессии, lease, турны, пины, выжимки."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from hellen_ledger.psi.bootstrap import build_ledger
from hellen_ledger.psi.contracts.alpha import (
    ClientId,
    ContextMode,
    DynAuthor,
    EffectKind,
    LeaseMismatchError,
    Session,
    SessionBusyError,
    SessionId,
    TurnAuthor,
    TurnId,
)
from hellen_ledger.psi.contracts.beta import active_pins
from hellen_ledger.psi.core import Ledger

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CLIENT = ClientId("c-1")
OTHER = ClientId("c-2")


def make_session(session_id: str = "s-1", mode: ContextMode = ContextMode.DYNAMIC) -> Session:
    return Session(
        id=SessionId(session_id),
        role="dev",
        cwd="/work",
        context_mode=mode,
        created_at=NOW,
    )


async def test_full_ledger_flow(tmp_path: Path) -> None:
    ledger: Ledger = build_ledger(tmp_path)
    await ledger.setup(now=NOW)
    session = make_session()
    await ledger.create_session(session)
    assert [item.id for item in await ledger.sessions()] == [session.id]

    lease = await ledger.acquire(
        session.id,
        client_id=CLIENT,
        host="host",
        pid=1,
        ttl_seconds=60,
        now=NOW,
    )
    assert lease.client_id == CLIENT

    user = await ledger.append_turn(
        session.id,
        author=TurnAuthor.USER,
        text="hello",
        now=NOW + timedelta(seconds=1),
        client_id=CLIENT,
    )
    assert user.branch == 0
    assert user.frame_id is None

    agent = await ledger.append_turn(
        session.id,
        author=TurnAuthor.AGENT,
        text="answer",
        frame_id="frame-1",
        parent_id=user.id,
        now=NOW + timedelta(seconds=2),
        client_id=CLIENT,
    )
    assert [turn.id for turn in await ledger.line(session.id)] == [user.id, agent.id]

    dyns = await ledger.dyn(session.id)
    assert [dyn.static_turn_id for dyn in dyns] == [user.id, agent.id]
    assert all(dyn.author is DynAuthor.FALLBACK for dyn in dyns)

    pin = await ledger.add_pin(
        session.id,
        text="remember",
        client_id=CLIENT,
        now=NOW + timedelta(seconds=3),
    )
    assert [item.id for item in await ledger.pins(session.id)] == [pin.id]
    assert [item.id for item in active_pins(await ledger.read(session.id), session.id)] == [pin.id]

    improved = await ledger.write_dyn(
        session.id,
        at_turn=user.id,
        text="agent summary",
        client_id=CLIENT,
        now=NOW + timedelta(seconds=4),
    )
    assert improved.author is DynAuthor.AGENT
    assert improved.supersedes is not None
    assert {dyn.static_turn_id for dyn in await ledger.dyn(session.id)} == {user.id, agent.id}

    effect = await ledger.add_effect(
        session.id,
        kind=EffectKind.WRITE,
        path="/work/file",
        undo_ref="commit:abc",
        client_id=CLIENT,
        now=NOW + timedelta(seconds=5),
    )
    assert effect.undo_ref == "commit:abc"

    assert await ledger.verify(session.id) == ()

    await ledger.release(session.id, client_id=CLIENT, now=NOW + timedelta(seconds=6))
    assert ledger.lease(session.id) is None
    free = await ledger.acquire(
        session.id,
        client_id=OTHER,
        host="host",
        pid=2,
        ttl_seconds=60,
        now=NOW + timedelta(seconds=7),
    )
    assert free.client_id == OTHER


async def test_lease_conflict_and_takeover(tmp_path: Path) -> None:
    ledger = build_ledger(tmp_path)
    await ledger.setup(now=NOW)
    session = make_session()
    await ledger.create_session(session)

    await ledger.acquire(session.id, client_id=CLIENT, host="host", pid=1, ttl_seconds=10, now=NOW)
    with pytest.raises(SessionBusyError):
        await ledger.acquire(
            session.id,
            client_id=OTHER,
            host="host",
            pid=2,
            ttl_seconds=10,
            now=NOW + timedelta(seconds=1),
        )

    taken = await ledger.acquire(
        session.id,
        client_id=OTHER,
        host="host",
        pid=2,
        ttl_seconds=10,
        now=NOW + timedelta(seconds=20),
    )
    assert taken.client_id == OTHER

    with pytest.raises(LeaseMismatchError):
        await ledger.heartbeat(session.id, client_id=CLIENT, now=NOW + timedelta(seconds=21))

    renewed = await ledger.heartbeat(session.id, client_id=OTHER, now=NOW + timedelta(seconds=22))
    assert renewed.client_id == OTHER


async def test_static_session_has_no_dyn(tmp_path: Path) -> None:
    ledger = build_ledger(tmp_path)
    await ledger.setup(now=NOW)
    session = make_session("s-static", ContextMode.STATIC)
    await ledger.create_session(session)
    await ledger.acquire(session.id, client_id=CLIENT, host="host", pid=1, ttl_seconds=60, now=NOW)

    turn = await ledger.append_turn(
        session.id,
        author=TurnAuthor.USER,
        text="hello",
        now=NOW + timedelta(seconds=1),
        client_id=CLIENT,
    )
    assert await ledger.dyn(session.id) == ()
    with pytest.raises(ValueError, match="static"):
        await ledger.write_dyn(
            session.id,
            at_turn=turn.id,
            text="no",
            client_id=CLIENT,
            now=NOW + timedelta(seconds=2),
        )
    assert await ledger.verify(session.id) == ()


async def test_writes_require_lease(tmp_path: Path) -> None:
    ledger = build_ledger(tmp_path)
    await ledger.setup(now=NOW)
    session = make_session()
    await ledger.create_session(session)

    with pytest.raises(LeaseMismatchError):
        await ledger.append_turn(
            session.id,
            author=TurnAuthor.USER,
            text="hello",
            now=NOW,
            client_id=CLIENT,
        )
    with pytest.raises(LeaseMismatchError):
        await ledger.add_pin(
            session.id,
            text="remember",
            client_id=CLIENT,
            now=NOW,
        )


async def test_unknown_turn_for_summary(tmp_path: Path) -> None:
    ledger = build_ledger(tmp_path)
    await ledger.setup(now=NOW)
    session = make_session()
    await ledger.create_session(session)
    await ledger.acquire(session.id, client_id=CLIENT, host="host", pid=1, ttl_seconds=60, now=NOW)
    with pytest.raises(KeyError):
        await ledger.write_dyn(
            session.id,
            at_turn=TurnId("missing"),
            text="x",
            client_id=CLIENT,
            now=NOW,
        )

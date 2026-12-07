"""tau/delta: файловый лог, манифесты и lease."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from hellen_alphabet.psi.contracts.alpha import Kind

from hellen_ledger.delta._internal.log import append_record, read_records
from hellen_ledger.delta._internal.store import FileStore
from hellen_ledger.psi.contracts.alpha import (
    SESSION_CREATED,
    ClientId,
    ContextMode,
    Lease,
    LogCorruptedError,
    LogRecord,
    Session,
    SessionExistsError,
    SessionId,
    Turn,
    TurnAuthor,
    TurnId,
    UnknownSessionError,
)
from hellen_ledger.psi.contracts.delta import record_to_data, turn_payload

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def session(session_id: str = "s-1") -> Session:
    return Session(
        id=SessionId(session_id),
        role="dev",
        cwd="/work",
        context_mode=ContextMode.DYNAMIC,
        created_at=NOW,
    )


def lease(client: str = "c-1") -> Lease:
    return Lease(
        client_id=ClientId(client),
        host="host",
        pid=1,
        acquired_at=NOW,
        heartbeat_at=NOW,
        ttl_seconds=30,
    )


async def test_setup_and_sessions(tmp_path: Path) -> None:
    store = FileStore(tmp_path)
    config = await store.setup(now=NOW)
    assert config.created_at == NOW
    assert (await store.setup(now=NOW)).id == config.id

    first = session("s-1")
    second = session("s-2")
    record = await store.create_session(first)
    await store.create_session(second)
    assert record.kind == SESSION_CREATED
    assert record.seq == 1
    assert [item.id for item in await store.sessions()] == [SessionId("s-1"), SessionId("s-2")]
    assert (await store.session(SessionId("s-1"))).role == "dev"

    with pytest.raises(SessionExistsError):
        await store.create_session(first)
    with pytest.raises(UnknownSessionError):
        await store.session(SessionId("missing"))


async def test_append_continues_seq(tmp_path: Path) -> None:
    store = FileStore(tmp_path)
    await store.setup(now=NOW)
    await store.create_session(session())

    turn = Turn(
        id=TurnId("t-1"),
        session_id=SessionId("s-1"),
        author=TurnAuthor.USER,
        text="hello",
        created_at=NOW + timedelta(seconds=1),
    )
    record = await store.append(
        SessionId("s-1"), Kind("turn_user"), turn_payload(turn), at=turn.created_at
    )
    assert record.seq == 2
    records = await store.read(SessionId("s-1"))
    assert [item.seq for item in records] == [1, 2]
    assert records[1].payload["text"] == "hello"


async def test_lease_exclusive_replace_and_drop(tmp_path: Path) -> None:
    store = FileStore(tmp_path)
    await store.setup(now=NOW)
    await store.create_session(session())

    first = lease("c-1")
    assert store.put_lease(SessionId("s-1"), first, exclusive=True)
    assert not store.put_lease(SessionId("s-1"), lease("c-2"), exclusive=True)
    assert store.lease(SessionId("s-1")) == first

    second = lease("c-2")
    assert store.put_lease(SessionId("s-1"), second, exclusive=False)
    assert store.lease(SessionId("s-1")) == second
    store.drop_lease(SessionId("s-1"))
    assert store.lease(SessionId("s-1")) is None


def test_partial_last_line_is_ignored(tmp_path: Path) -> None:
    path = tmp_path / "log.jsonl"
    record = LogRecord(seq=1, at=NOW, kind=Kind("event"), payload={"x": 1})
    append_record(path, record)
    path.write_text(path.read_text(encoding="utf-8") + '{"schema": 1', encoding="utf-8")
    assert read_records(path) == (record,)


def test_corrupted_middle_line_raises(tmp_path: Path) -> None:
    path = tmp_path / "log.jsonl"
    first = LogRecord(seq=1, at=NOW, kind=Kind("event"), payload={})
    last = LogRecord(seq=2, at=NOW, kind=Kind("event"), payload={})
    path.write_text(
        "\n".join(
            [
                json.dumps(record_to_data(first)),
                "not-json",
                json.dumps(record_to_data(last)),
                "",
            ]
        ),
        encoding="utf-8",
    )
    with pytest.raises(LogCorruptedError):
        read_records(path)

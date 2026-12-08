"""tau/delta: формат записей и payload'ов, forward-compat."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from hellen_alphabet.psi.contracts.alpha import Kind

from hellen_ledger.psi.contracts.alpha import (
    ClientId,
    ContextMode,
    DynAuthor,
    DynId,
    DynTurn,
    Effect,
    EffectId,
    EffectKind,
    Lease,
    LeaseEvent,
    LogRecord,
    Pin,
    PinAuthor,
    PinId,
    SchemaTooNewError,
    Session,
    SessionId,
    StoreConfig,
    StoreId,
    Turn,
    TurnAuthor,
    TurnId,
)
from hellen_ledger.psi.contracts.delta import (
    dyn_from,
    dyn_payload,
    effect_from,
    effect_payload,
    lease_from_data,
    lease_payload,
    lease_to_data,
    pin_from,
    pin_payload,
    record_from_data,
    record_to_data,
    session_from_data,
    session_to_data,
    store_config_from_data,
    store_config_to_data,
    turn_from,
    turn_payload,
)

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def session() -> Session:
    return Session(
        id=SessionId("s-1"),
        role="dev",
        cwd="/work",
        context_mode=ContextMode.DYNAMIC,
        role_rev=3,
        created_at=NOW,
    )


def turn() -> Turn:
    return Turn(
        id=TurnId("t-1"),
        session_id=SessionId("s-1"),
        author=TurnAuthor.USER,
        text="hello",
        created_at=NOW,
    )


def test_record_roundtrip_preserves_unknown_payload() -> None:
    record = LogRecord(
        seq=1,
        at=NOW,
        kind=Kind("future_kind"),
        payload={"x": 1, "nested": {"y": 2}},
    )
    data = record_to_data(record)
    restored = record_from_data(data)
    assert restored == record
    assert restored.payload["nested"] == {"y": 2}


def test_known_payload_keeps_extra_fields_in_raw_record() -> None:
    data = turn_payload(turn())
    data["extra"] = 42
    record = LogRecord(
        seq=1,
        at=NOW,
        kind=Kind("turn_user"),
        payload=data,
    )
    parsed = turn_from(record, SessionId("s-1"))
    assert parsed.text == "hello"
    assert record.payload["extra"] == 42


def test_schema_from_future_is_rejected() -> None:
    with pytest.raises(SchemaTooNewError):
        record_from_data({"schema": 2, "seq": 1, "at": NOW.isoformat(), "kind": "x", "payload": {}})


def test_session_and_store_roundtrip() -> None:
    original = session()
    assert session_from_data(session_to_data(original)) == original
    config = StoreConfig(id=StoreId("st-1"), created_at=NOW)
    assert store_config_from_data(store_config_to_data(config)) == config


def test_dyn_pin_effect_roundtrip() -> None:
    dyn = DynTurn(
        id=DynId("d-1"),
        session_id=SessionId("s-1"),
        static_turn_id=TurnId("t-1"),
        covers_from=1,
        covers_to=1,
        text="summary",
        author=DynAuthor.FALLBACK,
        created_at=NOW,
    )
    record = LogRecord(seq=2, at=NOW, kind=Kind("dyn"), payload=dyn_payload(dyn))
    assert dyn_from(record, SessionId("s-1")) == dyn

    pin = Pin(
        id=PinId("p-1"),
        session_id=SessionId("s-1"),
        text="remember",
        author=PinAuthor.USER,
        created_at=NOW,
    )
    pin_record = LogRecord(seq=3, at=NOW, kind=Kind("pin"), payload=pin_payload(pin))
    assert pin_from(pin_record, SessionId("s-1")) == pin

    effect = Effect(
        id=EffectId("e-1"),
        session_id=SessionId("s-1"),
        kind=EffectKind.WRITE,
        path="/x",
        undo_ref="commit:abc",
        created_at=NOW,
    )
    effect_record = LogRecord(seq=4, at=NOW, kind=Kind("effect"), payload=effect_payload(effect))
    assert effect_from(effect_record, SessionId("s-1")) == effect


def test_lease_roundtrip_and_payload() -> None:
    lease = Lease(
        client_id=ClientId("c-1"),
        host="host",
        pid=1,
        acquired_at=NOW,
        heartbeat_at=NOW,
        ttl_seconds=30,
    )
    assert lease_from_data(lease_to_data(lease)) == lease
    payload = lease_payload(LeaseEvent.ACQUIRED, ClientId("c-1"))
    assert payload["lease_event"] == "acquired"
    assert payload["previous_client_id"] is None

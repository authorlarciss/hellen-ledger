"""Формат лога и payload'ов: DTO ↔ JSON-совместимые словари.

Имена полей — часть публичного формата. Неизвестные поля payload
сохраняются: forward-compat означает «сырая запись не теряется», а не
«пропускаем незнакомое».
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, cast

from hellen_alphabet.psi.contracts.alpha import Kind

from hellen_ledger.psi.contracts.alpha import (
    SCHEMA_VERSION,
    Assembled,
    Budget,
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
    RecordDecodeError,
    SchemaTooNewError,
    Session,
    SessionId,
    StoreConfig,
    StoreId,
    Turn,
    TurnAuthor,
    TurnId,
)

Json = dict[str, Any]


def _need(payload: dict[str, Any], key: str) -> Any:
    if key not in payload:
        raise RecordDecodeError(f"payload is missing {key!r}")
    return payload[key]


def _text(payload: dict[str, Any], key: str) -> str:
    value = _need(payload, key)
    if not isinstance(value, str) or not value:
        raise RecordDecodeError(f"payload {key!r} must be a non-empty string")
    return value


def _moment(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError) as error:
        raise RecordDecodeError(f"bad datetime {value!r}") from error
    if parsed.tzinfo is None:
        raise RecordDecodeError("datetime must be timezone-aware")
    return parsed.astimezone(UTC)


# ------------------------------------------------------------- записи


def record_to_data(record: LogRecord) -> Json:
    """Строка лога → словарь (ключ `schema`, как в ADR-0011)."""
    return {
        "schema": record.schema_version,
        "seq": record.seq,
        "at": record.at.isoformat(),
        "kind": str(record.kind),
        "payload": record.payload,
    }


def record_from_data(data: Json) -> LogRecord:
    """Словарь → запись; `schema` из будущего — ошибка, не «пропустим»."""
    schema = data.get("schema", SCHEMA_VERSION)
    if not isinstance(schema, int) or isinstance(schema, bool) or schema < 1:
        raise RecordDecodeError("record schema must be a positive integer")
    if schema > SCHEMA_VERSION:
        raise SchemaTooNewError(f"record schema {schema} is newer than {SCHEMA_VERSION}")
    seq = data.get("seq")
    if not isinstance(seq, int) or isinstance(seq, bool) or seq < 1:
        raise RecordDecodeError("record seq must be a positive integer")
    at = _moment(str(data.get("at", "")))
    kind_raw = data.get("kind")
    if not isinstance(kind_raw, str):
        raise RecordDecodeError("record kind must be a string")
    payload = data.get("payload", {})
    if not isinstance(payload, dict):
        raise RecordDecodeError("record payload must be an object")
    return LogRecord(
        seq=seq,
        at=at,
        kind=Kind(kind_raw),
        payload=cast(Json, payload),
        schema_version=schema,
    )


# ------------------------------------------------------------- payload'ы


def session_payload(session: Session) -> Json:
    """Payload для `session_created`."""
    return {
        "role": session.role,
        "role_rev": session.role_rev,
        "cwd": session.cwd,
        "context_mode": str(session.context_mode),
        "project": session.project,
        "parent_session": (
            str(session.parent_session) if session.parent_session is not None else None
        ),
    }


def session_to_data(session: Session) -> Json:
    """Манифест сессии (`session.json`)."""
    return {
        "id": str(session.id),
        "role": session.role,
        "role_rev": session.role_rev,
        "cwd": session.cwd,
        "project": session.project,
        "context_mode": str(session.context_mode),
        "parent_session": (
            str(session.parent_session) if session.parent_session is not None else None
        ),
        "budget": None
        if session.budget is None
        else {
            "turns": session.budget.turns,
            "tokens_in": session.budget.tokens_in,
            "minutes": session.budget.minutes,
        },
        "created_at": session.created_at.isoformat(),
    }


def session_from_data(data: Json) -> Session:
    """Манифест сессии из словаря."""
    budget_raw = data.get("budget")
    budget = None
    if budget_raw is not None:
        if not isinstance(budget_raw, dict):
            raise RecordDecodeError("session budget must be an object or null")
        budget = Budget(
            turns=cast(int | None, budget_raw.get("turns")),
            tokens_in=cast(int | None, budget_raw.get("tokens_in")),
            minutes=cast(int | None, budget_raw.get("minutes")),
        )
    parent = data.get("parent_session")
    return Session(
        id=SessionId(str(_need(data, "id"))),
        role=str(_need(data, "role")),
        cwd=str(_need(data, "cwd")),
        project=None if data.get("project") is None else str(data["project"]),
        context_mode=ContextMode(str(data.get("context_mode", "dynamic"))),
        parent_session=None if parent is None else SessionId(str(parent)),
        budget=budget,
        role_rev=None if data.get("role_rev") is None else int(data["role_rev"]),
        created_at=_moment(str(_need(data, "created_at"))),
    )


def store_config_to_data(config: StoreConfig) -> Json:
    """Манифест хранилища (`store.json`)."""
    return {
        "id": str(config.id),
        "schema_version": config.schema_version,
        "created_at": config.created_at.isoformat(),
    }


def store_config_from_data(data: Json) -> StoreConfig:
    """Манифест хранилища из словаря."""
    return StoreConfig(
        id=StoreId(str(_need(data, "id"))),
        schema_version=int(_need(data, "schema_version")),
        created_at=_moment(str(_need(data, "created_at"))),
    )


def turn_payload(turn: Turn) -> Json:
    """Payload для `turn_user` / `turn_agent`."""
    return {
        "turn_id": str(turn.id),
        "author": str(turn.author),
        "text": turn.text,
        "parent_id": str(turn.parent_id) if turn.parent_id is not None else None,
        "branch": turn.branch,
        "frame_id": turn.frame_id,
    }


def turn_from(record: LogRecord, session_id: SessionId) -> Turn:
    """Турн из записи."""
    payload = record.payload
    try:
        return Turn(
            id=TurnId(_text(payload, "turn_id")),
            session_id=session_id,
            author=TurnAuthor(_text(payload, "author")),
            text=_text(payload, "text"),
            parent_id=(
                None if payload.get("parent_id") is None else TurnId(str(payload["parent_id"]))
            ),
            branch=int(payload.get("branch", 0)),
            frame_id=None if payload.get("frame_id") is None else str(payload["frame_id"]),
            created_at=record.at,
        )
    except (TypeError, ValueError) as error:
        raise RecordDecodeError(f"bad turn payload: {error}") from error


def dyn_payload(turn: DynTurn) -> Json:
    """Payload для `dyn`."""
    return {
        "dyn_id": str(turn.id),
        "static_turn_id": str(turn.static_turn_id),
        "covers": [turn.covers_from, turn.covers_to],
        "author": str(turn.author),
        "supersedes": str(turn.supersedes) if turn.supersedes is not None else None,
        "dyn_parent": str(turn.dyn_parent) if turn.dyn_parent is not None else None,
        "text": turn.text,
    }


def dyn_from(record: LogRecord, session_id: SessionId) -> DynTurn:
    """Выжимка из записи."""
    payload = record.payload
    covers = _need(payload, "covers")
    if not isinstance(covers, list | tuple) or len(covers) != 2:
        raise RecordDecodeError("dyn covers must be a pair")
    try:
        return DynTurn(
            id=DynId(_text(payload, "dyn_id")),
            session_id=session_id,
            static_turn_id=TurnId(_text(payload, "static_turn_id")),
            covers_from=int(covers[0]),
            covers_to=int(covers[1]),
            text=_text(payload, "text"),
            author=DynAuthor(_text(payload, "author")),
            supersedes=(
                None if payload.get("supersedes") is None else DynId(str(payload["supersedes"]))
            ),
            dyn_parent=(
                None if payload.get("dyn_parent") is None else DynId(str(payload["dyn_parent"]))
            ),
            created_at=record.at,
        )
    except (TypeError, ValueError) as error:
        raise RecordDecodeError(f"bad dyn payload: {error}") from error


def pin_payload(pin: Pin) -> Json:
    """Payload для `pin`."""
    return {
        "pin_id": str(pin.id),
        "text": pin.text,
        "author": str(pin.author),
        "supersedes": str(pin.supersedes) if pin.supersedes is not None else None,
    }


def pin_from(record: LogRecord, session_id: SessionId) -> Pin:
    """Пин из записи."""
    payload = record.payload
    try:
        return Pin(
            id=PinId(_text(payload, "pin_id")),
            session_id=session_id,
            text=_text(payload, "text"),
            author=PinAuthor(str(payload.get("author", "user"))),
            supersedes=(
                None if payload.get("supersedes") is None else PinId(str(payload["supersedes"]))
            ),
            created_at=record.at,
        )
    except (TypeError, ValueError) as error:
        raise RecordDecodeError(f"bad pin payload: {error}") from error


def effect_payload(effect: Effect) -> Json:
    """Payload для `effect`."""
    return {
        "effect_id": str(effect.id),
        "effect_kind": str(effect.kind),
        "path": effect.path,
        "hash": effect.hash,
        "undo_ref": effect.undo_ref,
        "irreversible": effect.irreversible,
    }


def effect_from(record: LogRecord, session_id: SessionId) -> Effect:
    """Эффект из записи."""
    payload = record.payload
    try:
        return Effect(
            id=EffectId(_text(payload, "effect_id")),
            session_id=session_id,
            kind=EffectKind(_text(payload, "effect_kind")),
            path=_text(payload, "path"),
            hash=None if payload.get("hash") is None else str(payload["hash"]),
            undo_ref=None if payload.get("undo_ref") is None else str(payload["undo_ref"]),
            irreversible=bool(payload.get("irreversible", False)),
            created_at=record.at,
        )
    except (TypeError, ValueError) as error:
        raise RecordDecodeError(f"bad effect payload: {error}") from error


def lease_payload(
    event: LeaseEvent,
    client_id: ClientId,
    previous: ClientId | None = None,
) -> Json:
    """Payload для `lease`."""
    return {
        "lease_event": str(event),
        "client_id": str(client_id),
        "previous_client_id": str(previous) if previous is not None else None,
    }


def lease_to_data(lease: Lease) -> Json:
    """Файл `lease.json`."""
    return {
        "client_id": str(lease.client_id),
        "host": lease.host,
        "pid": lease.pid,
        "acquired_at": lease.acquired_at.isoformat(),
        "heartbeat_at": lease.heartbeat_at.isoformat(),
        "ttl_seconds": lease.ttl_seconds,
    }


def lease_from_data(data: Json) -> Lease:
    """Lease из файла."""
    return Lease(
        client_id=ClientId(str(_need(data, "client_id"))),
        host=str(_need(data, "host")),
        pid=int(_need(data, "pid")),
        acquired_at=_moment(str(_need(data, "acquired_at"))),
        heartbeat_at=_moment(str(_need(data, "heartbeat_at"))),
        ttl_seconds=int(_need(data, "ttl_seconds")),
    )


def assembled_to_data(assembled: Assembled) -> Json:
    """Результат сборки для CLI/тестов."""
    return {"prompt": assembled.prompt, "frame_id": assembled.frame_id}


__all__ = [
    "assembled_to_data",
    "dyn_from",
    "dyn_payload",
    "effect_from",
    "effect_payload",
    "lease_from_data",
    "lease_payload",
    "lease_to_data",
    "pin_from",
    "pin_payload",
    "record_from_data",
    "record_to_data",
    "session_from_data",
    "session_payload",
    "session_to_data",
    "store_config_from_data",
    "store_config_to_data",
    "turn_from",
    "turn_payload",
]

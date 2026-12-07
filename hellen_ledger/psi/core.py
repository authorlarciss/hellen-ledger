"""Фасад летописи: сессии, турны, пины, lease и проверки.

Внутри нет формата лога: `delta` пишет, `beta` читает. Фасад задаёт
правила: писать может только держатель lease, в dynamic-сессии у турна
появляется fallback-выжимка 1:1.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from hellen_alphabet.psi.contracts.alpha import Kind

from hellen_ledger.psi.contracts.alpha import (
    DYN,
    EFFECT,
    LEASE,
    PIN,
    TURN_AGENT,
    TURN_USER,
    ClientId,
    ContextMode,
    DynAuthor,
    DynTurn,
    Effect,
    EffectKind,
    Lease,
    LeaseEvent,
    LeaseMismatchError,
    LogRecord,
    Pin,
    PinAuthor,
    PinId,
    Problem,
    Session,
    SessionBusyError,
    SessionId,
    StoreConfig,
    Turn,
    TurnAuthor,
    TurnId,
)
from hellen_ledger.psi.contracts.beta import (
    MAX_AGENT_SUMMARY,
    active_dyn,
    active_pins,
    line,
    mechanical_excerpt,
    next_branch,
    turns_from,
    verify,
)
from hellen_ledger.psi.contracts.delta import (
    ILedgerStore,
    dyn_payload,
    effect_payload,
    lease_payload,
    pin_payload,
    turn_payload,
)
from hellen_ledger.psi.contracts.iota import (
    new_dyn_id,
    new_effect_id,
    new_pin_id,
    new_turn_id,
)


@dataclass(frozen=True, slots=True)
class Ledger:
    """Летопись поверх конкретного хранилища."""

    store: ILedgerStore

    async def setup(self, *, now: datetime, store_id: str | None = None) -> StoreConfig:
        return await self.store.setup(now=now, store_id=store_id)

    def config(self) -> StoreConfig:
        return self.store.config()

    async def create_session(self, session: Session) -> Session:
        await self.store.create_session(session)
        return session

    async def sessions(self) -> tuple[Session, ...]:
        return await self.store.sessions()

    async def session(self, session_id: SessionId) -> Session:
        return await self.store.session(session_id)

    async def read(self, session_id: SessionId) -> tuple[LogRecord, ...]:
        return await self.store.read(session_id)

    async def append(
        self,
        session_id: SessionId,
        kind: Kind,
        payload: dict[str, Any],
        *,
        at: datetime,
    ) -> LogRecord:
        return await self.store.append(session_id, kind, payload, at=at)

    # --------------------------------------------------------------- lease

    async def acquire(
        self,
        session_id: SessionId,
        *,
        client_id: ClientId,
        host: str,
        pid: int,
        ttl_seconds: int,
        now: datetime,
        force: bool = False,
    ) -> Lease:
        """Захватить сессию; протухший lease перехватывается с событием."""
        current = self.store.lease(session_id)
        if current is not None and current.client_id == client_id:
            return await self._heartbeat(session_id, current, now)

        if current is not None and not current.expired(now) and not force:
            raise SessionBusyError(str(current.client_id), current.heartbeat_at.isoformat())

        lease = Lease(
            client_id=client_id,
            host=host,
            pid=pid,
            acquired_at=now,
            heartbeat_at=now,
            ttl_seconds=ttl_seconds,
        )
        exclusive = current is None
        if not self.store.put_lease(session_id, lease, exclusive=exclusive):
            latest = self.store.lease(session_id)
            holder = str(latest.client_id) if latest is not None else "unknown"
            raise SessionBusyError(holder, now.isoformat())
        event = LeaseEvent.ACQUIRED if current is None else LeaseEvent.TAKEN_OVER
        previous = current.client_id if current is not None else None
        await self.store.append(
            session_id,
            LEASE,
            lease_payload(event, client_id, previous),
            at=now,
        )
        return lease

    async def heartbeat(
        self, session_id: SessionId, *, client_id: ClientId, now: datetime
    ) -> Lease:
        """Продлить свой lease."""
        current = self._require_lease(session_id, client_id)
        return await self._heartbeat(session_id, current, now)

    async def _heartbeat(self, session_id: SessionId, current: Lease, now: datetime) -> Lease:
        lease = Lease(
            client_id=current.client_id,
            host=current.host,
            pid=current.pid,
            acquired_at=current.acquired_at,
            heartbeat_at=now,
            ttl_seconds=current.ttl_seconds,
        )
        self.store.put_lease(session_id, lease, exclusive=False)
        await self.store.append(
            session_id,
            LEASE,
            lease_payload(LeaseEvent.HEARTBEAT, current.client_id),
            at=now,
        )
        return lease

    async def release(self, session_id: SessionId, *, client_id: ClientId, now: datetime) -> None:
        """Освободить свой lease."""
        self._require_lease(session_id, client_id)
        self.store.drop_lease(session_id)
        await self.store.append(
            session_id,
            LEASE,
            lease_payload(LeaseEvent.RELEASED, client_id),
            at=now,
        )

    def _require_lease(self, session_id: SessionId, client_id: ClientId) -> Lease:
        current = self.store.lease(session_id)
        if current is None or current.client_id != client_id:
            raise LeaseMismatchError("operation requires the lease holder")
        return current

    # --------------------------------------------------------------- turns

    async def append_turn(
        self,
        session_id: SessionId,
        *,
        author: TurnAuthor,
        text: str,
        now: datetime,
        client_id: ClientId,
        parent_id: TurnId | None = None,
        frame_id: str | None = None,
    ) -> Turn:
        """Записать турн; в dynamic-сессии сразу пишется fallback-выжимка."""
        self._require_lease(session_id, client_id)
        session = await self.store.session(session_id)
        records = await self.store.read(session_id)
        turns = turns_from(records, session_id)
        turn = Turn(
            id=new_turn_id(),
            session_id=session_id,
            author=author,
            text=text,
            parent_id=parent_id,
            branch=next_branch(turns, parent_id),
            frame_id=frame_id,
            created_at=now,
        )
        kind = TURN_USER if author is TurnAuthor.USER else TURN_AGENT
        record = await self.store.append(session_id, kind, turn_payload(turn), at=now)
        if session.context_mode is ContextMode.DYNAMIC:
            dyn = DynTurn(
                id=new_dyn_id(),
                session_id=session_id,
                static_turn_id=turn.id,
                covers_from=record.seq,
                covers_to=record.seq,
                text=mechanical_excerpt(turn.text),
                author=DynAuthor.FALLBACK,
                created_at=now,
            )
            await self.store.append(session_id, DYN, dyn_payload(dyn), at=now)
        return turn

    async def add_pin(
        self,
        session_id: SessionId,
        *,
        text: str,
        client_id: ClientId,
        now: datetime,
        supersedes: PinId | None = None,
    ) -> Pin:
        """Добавить пин от держателя lease."""
        self._require_lease(session_id, client_id)
        pin = Pin(
            id=new_pin_id(),
            session_id=session_id,
            text=text,
            author=PinAuthor.USER,
            supersedes=supersedes,
            created_at=now,
        )
        await self.store.append(session_id, PIN, pin_payload(pin), at=now)
        return pin

    async def write_dyn(
        self,
        session_id: SessionId,
        *,
        at_turn: TurnId,
        text: str,
        client_id: ClientId,
        now: datetime,
    ) -> DynTurn:
        """Перекрыть активную выжимку турна агентской версией."""
        self._require_lease(session_id, client_id)
        session = await self.store.session(session_id)
        if session.context_mode is ContextMode.STATIC:
            raise ValueError("static session has no dynamic layer")
        cleaned = " ".join(text.split())
        if not cleaned:
            raise ValueError("summary must be non-empty")
        if len(cleaned) > MAX_AGENT_SUMMARY:
            raise ValueError(f"summary is longer than {MAX_AGENT_SUMMARY} characters")
        records = await self.store.read(session_id)
        turns = turns_from(records, session_id)
        if all(turn.id != at_turn for turn in turns):
            raise KeyError(f"unknown turn: {at_turn}")
        previous = next(
            (dyn for dyn in active_dyn(records, session_id) if dyn.static_turn_id == at_turn),
            None,
        )
        turn_record = next(record for record in records if record.payload.get("turn_id") == at_turn)
        dyn = DynTurn(
            id=new_dyn_id(),
            session_id=session_id,
            static_turn_id=at_turn,
            covers_from=previous.covers_from if previous is not None else turn_record.seq,
            covers_to=previous.covers_to if previous is not None else turn_record.seq,
            text=cleaned,
            author=DynAuthor.AGENT,
            supersedes=previous.id if previous is not None else None,
            dyn_parent=previous.id if previous is not None else None,
            created_at=now,
        )
        await self.store.append(session_id, DYN, dyn_payload(dyn), at=now)
        return dyn

    async def add_effect(
        self,
        session_id: SessionId,
        *,
        kind: EffectKind,
        path: str,
        client_id: ClientId,
        now: datetime,
        hash: str | None = None,
        undo_ref: str | None = None,
        irreversible: bool = False,
    ) -> Effect:
        """Записать эффект от держателя lease."""
        self._require_lease(session_id, client_id)
        effect = Effect(
            id=new_effect_id(),
            session_id=session_id,
            kind=kind,
            path=path,
            hash=hash,
            undo_ref=undo_ref,
            irreversible=irreversible,
            created_at=now,
        )
        await self.store.append(session_id, EFFECT, effect_payload(effect), at=now)
        return effect

    # --------------------------------------------------------------- чтение

    async def line(self, session_id: SessionId, *, tip: TurnId | None = None) -> tuple[Turn, ...]:
        records = await self.store.read(session_id)
        return line(turns_from(records, session_id), tip=tip)

    async def pins(self, session_id: SessionId) -> tuple[Pin, ...]:
        records = await self.store.read(session_id)
        return active_pins(records, session_id)

    async def dyn(self, session_id: SessionId) -> tuple[DynTurn, ...]:
        records = await self.store.read(session_id)
        return active_dyn(records, session_id)

    async def verify(self, session_id: SessionId) -> tuple[Problem, ...]:
        records = await self.store.read(session_id)
        session = await self.store.session(session_id)
        return verify(records, session)

    def lease(self, session_id: SessionId) -> Lease | None:
        return self.store.lease(session_id)


__all__ = ["Ledger"]

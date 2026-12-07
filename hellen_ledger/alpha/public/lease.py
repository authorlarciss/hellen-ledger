"""Lease: право записи в сессию, выданное одному клиенту."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum

from hellen_ledger.alpha.public.ids import ClientId


class LeaseEvent(StrEnum):
    """Событие захвата, попадающее в лог."""

    ACQUIRED = "acquired"
    HEARTBEAT = "heartbeat"
    RELEASED = "released"
    TAKEN_OVER = "taken_over"


@dataclass(frozen=True, slots=True)
class Lease:
    """Захват сессии клиентом."""

    client_id: ClientId
    host: str
    pid: int
    acquired_at: datetime
    heartbeat_at: datetime
    ttl_seconds: int

    def __post_init__(self) -> None:
        if not str(self.client_id):
            raise ValueError("lease client_id must be non-empty")
        if not self.host.strip():
            raise ValueError("lease host must be non-empty")
        for name, number in (("pid", self.pid), ("ttl_seconds", self.ttl_seconds)):
            if isinstance(number, bool) or not isinstance(number, int) or number <= 0:
                raise ValueError(f"lease {name} must be a positive integer")
        for name, moment in (
            ("acquired_at", self.acquired_at),
            ("heartbeat_at", self.heartbeat_at),
        ):
            if moment.tzinfo is None or moment.utcoffset() is None:
                raise ValueError(f"lease {name} must be timezone-aware")
        acquired = self.acquired_at.astimezone(UTC)
        heartbeat = self.heartbeat_at.astimezone(UTC)
        if heartbeat < acquired:
            raise ValueError("lease heartbeat cannot precede acquisition")
        object.__setattr__(self, "acquired_at", acquired)
        object.__setattr__(self, "heartbeat_at", heartbeat)

    def expired(self, now: datetime) -> bool:
        """Протух ли lease к моменту `now`."""
        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("now must be timezone-aware")
        elapsed = (now.astimezone(UTC) - self.heartbeat_at).total_seconds()
        return elapsed > self.ttl_seconds


__all__ = ["Lease", "LeaseEvent"]

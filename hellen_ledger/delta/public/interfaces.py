"""Порты летописи: лог сессии и файловое хранилище."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any

from hellen_alphabet.psi.contracts.alpha import Kind

from hellen_ledger.psi.contracts.alpha import (
    Lease,
    LogRecord,
    Session,
    SessionId,
    StoreConfig,
)


class ISessionLog(ABC):
    """Append-only лог одной сессии."""

    @abstractmethod
    async def append(
        self,
        session_id: SessionId,
        kind: Kind,
        payload: dict[str, Any],
        *,
        at: datetime,
    ) -> LogRecord:
        """Дописать запись, продолжив `seq`."""

    @abstractmethod
    async def read(self, session_id: SessionId) -> tuple[LogRecord, ...]:
        """Все записи сессии в порядке `seq`."""


class ILedgerStore(ISessionLog):
    """Файловое хранилище: манифесты, сессии, лог, lease."""

    @abstractmethod
    async def setup(self, *, now: datetime, store_id: str | None = None) -> StoreConfig:
        """Создать хранилище, если его нет. Идемпотентно."""

    @abstractmethod
    def config(self) -> StoreConfig:
        """Манифест хранилища."""

    @abstractmethod
    async def create_session(self, session: Session) -> LogRecord:
        """Создать сессию: манифест + `session_created`."""

    @abstractmethod
    async def sessions(self) -> tuple[Session, ...]:
        """Все сессии по дате создания."""

    @abstractmethod
    async def session(self, session_id: SessionId) -> Session:
        """Манифест одной сессии."""

    @abstractmethod
    def lease(self, session_id: SessionId) -> Lease | None:
        """Текущий захват или `None`."""

    @abstractmethod
    def put_lease(self, session_id: SessionId, lease: Lease, *, exclusive: bool) -> bool:
        """Записать захват; `False` — exclusive-файл уже существует."""

    @abstractmethod
    def drop_lease(self, session_id: SessionId) -> None:
        """Снять файл захвата."""


__all__ = ["ILedgerStore", "ISessionLog"]

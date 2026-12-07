"""Файловое хранилище: `store.json`, манифесты сессий, лог, lease.

Публичные методы `async` (конвенция экосистемы), внутри — синхронный
файловый ввод-вывод без `await`: блокировка минимальна.
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, cast

from hellen_alphabet.psi.contracts.alpha import Kind

from hellen_ledger.delta._internal.lease import (
    create_exclusive,
    read_lease,
    remove_lease,
    replace_lease,
)
from hellen_ledger.delta._internal.log import append_record, read_records
from hellen_ledger.delta._internal.paths import Layout
from hellen_ledger.delta.public.interfaces import ILedgerStore
from hellen_ledger.delta.public.payloads import (
    session_from_data,
    session_payload,
    session_to_data,
    store_config_from_data,
    store_config_to_data,
)
from hellen_ledger.psi.contracts.alpha import (
    STORE_SCHEMA_VERSION,
    Lease,
    LogRecord,
    Session,
    SessionExistsError,
    SessionId,
    StoreConfig,
    StoreId,
    StoreNotInitializedError,
    UnknownSessionError,
)

Json = dict[str, Any]


def _write_json(path: Path, data: Json) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    os.replace(temporary, path)


def _read_json(path: Path) -> Json:
    return cast(Json, json.loads(path.read_text(encoding="utf-8")))


class FileStore(ILedgerStore):
    """Хранилище на файлах: истина — каталог сессий и их логи."""

    def __init__(self, root: Path) -> None:
        self._layout = Layout(root=root)

    # ---------------------------------------------------------------- setup

    async def setup(self, *, now: datetime, store_id: str | None = None) -> StoreConfig:
        """Создать хранилище, если его нет. Идемпотентно."""
        layout = self._layout
        layout.root.mkdir(parents=True, exist_ok=True)
        layout.sessions_dir.mkdir(parents=True, exist_ok=True)
        layout.summaries_dir.mkdir(parents=True, exist_ok=True)
        if layout.store_file.exists():
            return self.config()
        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("now must be timezone-aware")
        config = StoreConfig(
            id=StoreId(store_id or f"st_{now.timestamp():.0f}"),
            schema_version=STORE_SCHEMA_VERSION,
            created_at=now,
        )
        _write_json(layout.store_file, store_config_to_data(config))
        return config

    def config(self) -> StoreConfig:
        """Манифест хранилища."""
        if not self._layout.store_file.exists():
            raise StoreNotInitializedError(str(self._layout.store_file))
        return store_config_from_data(_read_json(self._layout.store_file))

    # ------------------------------------------------------------- сессии

    async def create_session(self, session: Session) -> LogRecord:
        """Создать сессию: манифест + запись `session_created`."""
        directory = self._layout.session_dir(str(session.id))
        if directory.exists():
            raise SessionExistsError(str(session.id))
        directory.mkdir(parents=True)
        self._layout.artifacts_dir(str(session.id)).mkdir()
        _write_json(self._layout.manifest_file(str(session.id)), session_to_data(session))
        return await self.append(
            session.id,
            Kind("session_created"),
            session_payload(session),
            at=session.created_at,
        )

    async def sessions(self) -> tuple[Session, ...]:
        """Все сессии хранилища, по дате создания."""
        layout = self._layout
        if not layout.sessions_dir.exists():
            return ()
        found: list[Session] = []
        for directory in sorted(layout.sessions_dir.iterdir()):
            manifest = directory / "session.json"
            if manifest.exists():
                found.append(session_from_data(_read_json(manifest)))
        found.sort(key=lambda item: item.created_at)
        return tuple(found)

    async def session(self, session_id: SessionId) -> Session:
        """Манифест одной сессии."""
        manifest = self._layout.manifest_file(str(session_id))
        if not manifest.exists():
            raise UnknownSessionError(str(session_id))
        return session_from_data(_read_json(manifest))

    # ---------------------------------------------------------------- лог

    async def append(
        self,
        session_id: SessionId,
        kind: Kind,
        payload: dict[str, Any],
        *,
        at: datetime,
    ) -> LogRecord:
        """Дописать запись в лог, продолжив нумерацию."""
        if not self._layout.session_dir(str(session_id)).exists():
            raise UnknownSessionError(str(session_id))
        record = LogRecord(
            seq=self._next_seq(session_id),
            at=at,
            kind=kind,
            payload=payload,
        )
        append_record(self._layout.log_file(str(session_id)), record)
        return record

    def _next_seq(self, session_id: SessionId) -> int:
        records = read_records(self._layout.log_file(str(session_id)))
        return records[-1].seq + 1 if records else 1

    async def read(self, session_id: SessionId) -> tuple[LogRecord, ...]:
        """Все записи лога сессии."""
        if not self._layout.session_dir(str(session_id)).exists():
            raise UnknownSessionError(str(session_id))
        return read_records(self._layout.log_file(str(session_id)))

    # --------------------------------------------------------------- lease

    def lease(self, session_id: SessionId) -> Lease | None:
        """Текущий захват, если есть."""
        if not self._layout.session_dir(str(session_id)).exists():
            raise UnknownSessionError(str(session_id))
        return read_lease(self._layout.lease_file(str(session_id)))

    def put_lease(self, session_id: SessionId, lease: Lease, *, exclusive: bool) -> bool:
        """Записать захват; `exclusive` — только если файла нет."""
        if not self._layout.session_dir(str(session_id)).exists():
            raise UnknownSessionError(str(session_id))
        path = self._layout.lease_file(str(session_id))
        if exclusive:
            return create_exclusive(path, lease)
        replace_lease(path, lease)
        return True

    def drop_lease(self, session_id: SessionId) -> None:
        """Снять файл захвата, если он есть."""
        remove_lease(self._layout.lease_file(str(session_id)))


__all__ = ["FileStore"]

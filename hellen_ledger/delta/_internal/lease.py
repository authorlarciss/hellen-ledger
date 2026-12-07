"""Механика `lease.json`: атомарный захват, замена, чтение, снятие."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, cast

from hellen_ledger.delta.public.payloads import lease_from_data, lease_to_data
from hellen_ledger.psi.contracts.alpha import Lease


def read_lease(path: Path) -> Lease | None:
    """Прочитать захват или `None`, если его нет."""
    if not path.exists():
        return None
    data = cast(dict[str, Any], json.loads(path.read_text(encoding="utf-8")))
    return lease_from_data(data)


def create_exclusive(path: Path, lease: Lease) -> bool:
    """Создать захват атомарно. `False` — файл уже существует."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return False
    try:
        os.write(
            descriptor,
            json.dumps(lease_to_data(lease), ensure_ascii=False, sort_keys=True).encode(),
        )
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    return True


def replace_lease(path: Path, lease: Lease) -> None:
    """Заменить захват атомарно (перехват или heartbeat)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(
        json.dumps(lease_to_data(lease), ensure_ascii=False, sort_keys=True),
        encoding="utf-8",
    )
    os.replace(temporary, path)


def remove_lease(path: Path) -> None:
    """Снять захват, если он есть."""
    path.unlink(missing_ok=True)


__all__ = ["create_exclusive", "read_lease", "remove_lease", "replace_lease"]

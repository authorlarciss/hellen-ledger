"""Миграции схемы записи: цепочка чистых шагов над сырым словарём.

Сырой словарь, а не `LogRecord`: миграция 1→2 должна уметь читать запись
старой версии, которую текущий DTO ещё не понимает. Неизвестные поля
сохраняются.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any

from hellen_ledger.psi.contracts.alpha import SCHEMA_VERSION, SchemaTooNewError


class MigrationError(ValueError):
    """Цепочка миграций не покрывает запрошенную версию."""


@dataclass(frozen=True, slots=True)
class RecordMigration:
    """Один шаг миграции записи."""

    from_version: int
    to_version: int
    transform: Callable[[dict[str, Any]], dict[str, Any]]

    def __post_init__(self) -> None:
        if self.from_version < 1 or self.to_version <= self.from_version:
            raise ValueError("record migration must move to a higher positive version")


def migrate_record_data(
    data: dict[str, Any],
    target_version: int = SCHEMA_VERSION,
    migrations: Iterable[RecordMigration] = (),
) -> dict[str, Any]:
    """Применить цепочку миграций к сырой записи."""
    if isinstance(target_version, bool) or not isinstance(target_version, int):
        raise TypeError("target_version must be an integer")
    if target_version > SCHEMA_VERSION:
        raise SchemaTooNewError(f"target schema {target_version} is newer than {SCHEMA_VERSION}")
    current_raw = data.get("schema", SCHEMA_VERSION)
    if not isinstance(current_raw, int) or isinstance(current_raw, bool) or current_raw < 1:
        raise MigrationError("record schema must be a positive integer")
    if target_version < current_raw:
        raise MigrationError(
            f"cannot downgrade record schema from {current_raw} to {target_version}"
        )

    steps: dict[int, RecordMigration] = {}
    for migration in migrations:
        if migration.from_version in steps:
            raise MigrationError(f"duplicate migration from version {migration.from_version}")
        steps[migration.from_version] = migration

    current = dict(data)
    current["schema"] = current_raw
    while current["schema"] < target_version:
        step = steps.get(current["schema"])
        if step is None:
            raise MigrationError(f"no migration from version {current['schema']}")
        migrated = step.transform(current)
        if migrated.get("schema") != step.to_version:
            raise MigrationError(
                f"migration {step.from_version}->{step.to_version} returned "
                f"schema {migrated.get('schema')!r}"
            )
        if migrated["schema"] > target_version:
            raise MigrationError(
                f"migration {step.from_version}->{step.to_version} overshoots "
                f"target {target_version}"
            )
        current = migrated
    return current


def migrate_records(
    records: Iterable[dict[str, Any]],
    target_version: int = SCHEMA_VERSION,
    migrations: Iterable[RecordMigration] = (),
) -> tuple[dict[str, Any], ...]:
    """Применить миграции к пачке записей."""
    catalog = tuple(migrations)
    return tuple(migrate_record_data(record, target_version, catalog) for record in records)


__all__ = [
    "MigrationError",
    "RecordMigration",
    "migrate_record_data",
    "migrate_records",
]

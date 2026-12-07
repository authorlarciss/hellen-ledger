"""tau/beta: миграции схемы записи."""

from __future__ import annotations

import pytest

import hellen_ledger.beta.public.migrations as migrations
from hellen_ledger.psi.contracts.alpha import SchemaTooNewError
from hellen_ledger.psi.contracts.beta import (
    MigrationError,
    RecordMigration,
    migrate_record_data,
    migrate_records,
)


def _add_field(version: int, field: str) -> RecordMigration:
    def transform(data: dict[str, object]) -> dict[str, object]:
        updated = dict(data)
        updated["schema"] = version
        updated[field] = True
        return updated

    return RecordMigration(from_version=version - 1, to_version=version, transform=transform)


def test_chain_and_unknown_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(migrations, "SCHEMA_VERSION", 2)
    data = {"schema": 1, "seq": 1, "kind": "turn_user", "payload": {"x": 1}}
    migrated = migrate_record_data(data, 2, [_add_field(2, "added")])
    assert migrated["schema"] == 2
    assert migrated["added"] is True
    assert migrated["payload"] == {"x": 1}


def test_migrate_records(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(migrations, "SCHEMA_VERSION", 2)
    result = migrate_records(
        ({"schema": 1, "seq": 1}, {"schema": 1, "seq": 2}),
        2,
        [_add_field(2, "added")],
    )
    assert [item["schema"] for item in result] == [2, 2]


def test_missing_step(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(migrations, "SCHEMA_VERSION", 2)
    with pytest.raises(MigrationError, match="no migration"):
        migrate_record_data({"schema": 1}, 2, [])


def test_downgrade(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(migrations, "SCHEMA_VERSION", 2)
    with pytest.raises(MigrationError, match="downgrade"):
        migrate_record_data({"schema": 2}, 1, [])


def test_duplicate_step(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(migrations, "SCHEMA_VERSION", 2)
    step = _add_field(2, "added")
    with pytest.raises(MigrationError, match="duplicate"):
        migrate_record_data({"schema": 1}, 2, [step, step])


def test_wrong_result_version(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(migrations, "SCHEMA_VERSION", 3)

    def transform(data: dict[str, object]) -> dict[str, object]:
        return {**data, "schema": 3}

    step = RecordMigration(from_version=1, to_version=2, transform=transform)
    with pytest.raises(MigrationError, match="returned"):
        migrate_record_data({"schema": 1}, 2, [step])


def test_overshoot(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(migrations, "SCHEMA_VERSION", 3)
    step = RecordMigration(
        from_version=1,
        to_version=3,
        transform=lambda data: {**data, "schema": 3},
    )
    with pytest.raises(MigrationError, match="overshoots"):
        migrate_record_data({"schema": 1}, 2, [step])


def test_future_target(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(migrations, "SCHEMA_VERSION", 2)
    with pytest.raises(SchemaTooNewError):
        migrate_record_data({"schema": 1}, 3, [])

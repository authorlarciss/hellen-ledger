# hellen-ledger

Летопись Hellenic: append-only журнал сессий, турнов, пинов, выжимок и
эффектов. Файлы — истина, индекс — пересобираемое производное. Зависит
только от `hellen-alphabet`.

## Что здесь есть

| Понятие | Смысл |
|---|---|
| `Session` | манифест: адрес роли и `role_rev`, каталог, проект, режим, бюджет |
| `Turn` | промпт или ответ; граф по `parent_id`, ветка по `branch` |
| `DynTurn` | выжимка турна 1:1; `fallback` пишется сразу, `agent` перекрывает |
| `Pin` | непреходящий факт; отмена — `supersedes` |
| `Effect` | изменение мира; `undo_ref` или явная необратимость |
| `Summary` | выжимка диапазона вне сессии |
| `LogRecord` | строка `log.jsonl`: `schema`, `seq`, `at`, `kind`, `payload` |
| `Lease` | один писатель на сессию, TTL и перехват |

`kind` — открытая строка из алфавита. Неизвестный вид не ошибка: запись
сохраняется и отдаётся как есть. Новый вид — регистрация, не релиз ядра.

## Раскладка

```
<root>/
  store.json
  sessions/<id>/
    session.json
    log.jsonl
    lease.json
    artifacts/
  summaries/
```

Манифесты — JSON: читаются глазами, диффятся, не нужен TOML-writer.
`log.jsonl` пишется одной строкой через `O_APPEND` + `fsync`.

## Пример

```python
import asyncio
from datetime import UTC, datetime
from pathlib import Path

from hellen_ledger.psi.bootstrap import build_ledger
from hellen_ledger.psi.contracts.alpha import (
    ClientId,
    ContextMode,
    Session,
    SessionId,
    TurnAuthor,
)


async def main() -> None:
    now = datetime.now(UTC)
    ledger = build_ledger(Path("/tmp/ledger"))
    await ledger.setup(now=now)
    session = Session(
        id=SessionId("s-1"),
        role="dev",
        cwd="/work",
        context_mode=ContextMode.DYNAMIC,
        created_at=now,
    )
    await ledger.create_session(session)
    lease = await ledger.acquire(
        session.id,
        client_id=ClientId("c-1"),
        host="host",
        pid=1,
        ttl_seconds=60,
        now=now,
    )
    assert lease.client_id == "c-1"
    turn = await ledger.append_turn(
        session.id,
        author=TurnAuthor.USER,
        text="hello",
        client_id=ClientId("c-1"),
        now=now,
    )
    print(await ledger.line(session.id))
    print(await ledger.verify(session.id))


asyncio.run(main())
```

## Границы

- Летопись **не знает модель**: `to_entities()` живёт в `hellen-bridge`
  (ADR-0002). Иначе появился бы второй стык «летопись ↔ модель».
- `kind` открыт, payload известных видов типизирован, неизвестные поля
  сохраняются (forward-compat).
- Схема записи версионирована; `migrate_record_data` применяет цепочку
  миграций к сырому словарю, а не к текущему DTO.
- Писать в сессию может только держатель lease; `open`/`acquire` разделены.

## Чего пока нет

- Сборки контекста и `frame_id` (ADR-0013/0018 легаси).
- Склада выжимок диапазона и привязок (`Summary` DTO есть, хранения нет).
- `verify`-индекса и CLI/MCP.
- `to_entities()` — следующий шаг `hellen-bridge`.

## Проверка

```bash
uv sync --extra dev
make check          # или: hellen check .
```

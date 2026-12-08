# Архитектура hellen-ledger

## Назначение

Летопись хранит след работы: сессии, турны, пины, выжимки, эффекты и lease.
Она не знает модель объектов и не собирает контекст — это следующие слои.
Зависимость — только `hellen-alphabet`. Контракт поверхности — **1**.

## Модули

| Модуль | Роль |
|---|---|
| `alpha` | DTO формата: записи, сессии, турны, пины, выжимки, lease, адреса |
| `beta` | правила: линия, активные пины/выжимки, `verify`, миграции |
| `gamma` | внешнее представление (каркас) |
| `delta` | порты `ISessionLog`/`ILedgerStore`, `FileStore`, lease, payload'ы |
| `epsilon` | независимые сервисы (каркас) |
| `iota` | генерация идентификаторов |
| `mu` | `__version__`, `CONTRACT_VERSION = 1` |
| `sigma` | журналирование |
| `zeta` | эксперименты (каркас) |
| `psi` | контракты, фасад `Ledger`, `build_ledger` |

Модули независимы; связи только через `psi/contracts/<module>.py`.
`psi` знает всех, его не знает никто.

## Формат записи

`log.jsonl` — одна JSON-строка на запись:

```json
{"schema": 1, "seq": 1, "at": "2026-01-01T00:00:00+00:00",
 "kind": "turn_user", "payload": {"turn_id": "t_...", "text": "..."}}
```

- `schema` — версия формата записи; больше текущей — `SchemaTooNewError`.
- `seq` — монотонный в сессии, `1..N`; проверяется `verify`.
- `at` — tz-aware, нормализуется в UTC.
- `kind` — открытая строка; известные виды (`turn_user`, `dyn`, `pin`,
  `effect`, `lease`, ...) имеют типизированный payload, неизвестные
  сохраняются как есть.
- `payload` известного вида может содержать лишние поля: они остаются в
  сырой записи, типизированное чтение их игнорирует.

Запись — `O_APPEND` одной строкой + `fsync`; читатель игнорирует неполную
последнюю строку и падает на битой средней (`LogCorruptedError`).

## Раскладка

```
<root>/store.json
<root>/sessions/<id>/session.json
<root>/sessions/<id>/log.jsonl
<root>/sessions/<id>/lease.json
<root>/sessions/<id>/artifacts/
<root>/summaries/
```

Манифесты — JSON, а не TOML: формат публичный, читаемый и диффится, а
TOML-writer не нужен. Это осознанное отклонение от легаси (ADR-0001).

## Схема и миграции

`SCHEMA_VERSION` записи и `STORE_SCHEMA_VERSION` хранилища — разные версии.
`migrate_record_data(data, target, migrations)` работает с сырым словарём:
миграция `1→2` должна уметь прочитать запись, которую текущий DTO ещё не
понимает. Цепочка проверяет разрывы, дубли, понижение и overshoot.

## Lease

`open` — чтение всем; `acquire` — один писатель. `lease.json` создаётся
атомарно (`O_CREAT|O_EXCL`), продлевается heartbeat, протухает по TTL и
перехватывается с событием `taken_over` в логе. Пины, турны, выжимки и
эффекты пишет только держатель lease.

## Фасад

`Ledger` (`psi/core.py`) — единственный вход:

- `setup`, `create_session`, `sessions`, `session`;
- сессия хранит `role` как адрес/ID роли и `role_rev` как снимок; ledger не
  интерпретирует роль и не проверяет её существование (ADR-0003);
- `acquire`/`heartbeat`/`release`;
- `append_turn` (в dynamic-сессии сразу пишет fallback-выжимку 1:1);
- `add_pin`, `write_dyn`, `add_effect`;
- `line`, `pins`, `dyn`, `verify`.

## Адреса

`hellen://ledger/session/<id>`, `hellen://ledger/turn/<id>`,
`hellen://ledger/summary/<id>`. Один синтаксис из алфавита, без `lar://`.

## Чего здесь пока нет

- Сборки контекста и `frame_id` (ADR-0013/0018 легаси).
- Склада выжимок диапазона и привязок (`Summary` DTO есть).
- `verify`-индекса, CLI и MCP.
- `to_entities()` — в `hellen-bridge`, потому что летопись не должна
  импортировать модель (ADR-0002).

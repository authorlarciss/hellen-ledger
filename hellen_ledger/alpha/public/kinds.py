"""Открытый словарь видов записи летописи.

`Kind` — открытая строка из алфавита. Известные виды объявлены здесь для
типизированного чтения; неизвестный вид не ошибка: запись сохраняется и
отдаётся как есть (forward-compat). Новый вид — регистрация, не релиз ядра.
"""

from __future__ import annotations

from hellen_alphabet.psi.contracts.alpha import Kind

SESSION_CREATED = Kind("session_created")
TURN_USER = Kind("turn_user")
TURN_AGENT = Kind("turn_agent")
EVENT = Kind("event")
DYN = Kind("dyn")
PIN = Kind("pin")
EFFECT = Kind("effect")
ATTACHMENT = Kind("attachment")
LEASE = Kind("lease")
ERROR = Kind("error")

#: Все виды, которые ядро умеет читать типизированно.
BUILTIN_KINDS: tuple[Kind, ...] = (
    SESSION_CREATED,
    TURN_USER,
    TURN_AGENT,
    EVENT,
    DYN,
    PIN,
    EFFECT,
    ATTACHMENT,
    LEASE,
    ERROR,
)

#: Виды, payload которых содержит турн.
TURN_KINDS: frozenset[Kind] = frozenset({TURN_USER, TURN_AGENT})


def is_builtin(kind: Kind) -> bool:
    """Известен ли вид ядру; неизвестный не запрещён."""
    return kind in BUILTIN_KINDS


__all__ = [
    "ATTACHMENT",
    "BUILTIN_KINDS",
    "DYN",
    "EFFECT",
    "ERROR",
    "EVENT",
    "LEASE",
    "PIN",
    "SESSION_CREATED",
    "TURN_AGENT",
    "TURN_KINDS",
    "TURN_USER",
    "is_builtin",
]

"""Проверка инвариантов лога: ошибки — значениями `Problem`."""

from __future__ import annotations

from hellen_ledger.beta.public.records import dyns_from, pins_from, turns_from
from hellen_ledger.beta.public.summaries import active_dyn
from hellen_ledger.psi.contracts.alpha import (
    DYN,
    PIN,
    ContextMode,
    LogRecord,
    Problem,
    ProblemKind,
    Session,
)


def verify(records: tuple[LogRecord, ...], session: Session) -> tuple[Problem, ...]:
    """Прогнать проверки лога; пустой список — всё сходится."""
    problems: list[Problem] = []

    # seq = 1..N без дублей и разрывов.
    for expected, record in enumerate(records, start=1):
        if record.seq != expected:
            problems.append(
                Problem(
                    kind=ProblemKind.SEQ_GAP,
                    detail=f"expected seq {expected}, got {record.seq}",
                )
            )

    try:
        turns = turns_from(records, session.id)
    except ValueError as error:
        problems.append(Problem(kind=ProblemKind.BAD_PAYLOAD, detail=str(error)))
        turns = ()
    turn_ids = {str(turn.id) for turn in turns}
    for turn in turns:
        if turn.parent_id is not None and str(turn.parent_id) not in turn_ids:
            problems.append(
                Problem(
                    kind=ProblemKind.BAD_PAYLOAD,
                    detail=f"turn {turn.id!r} has unknown parent {turn.parent_id!r}",
                )
            )

    try:
        dyns = dyns_from(records, session.id)
    except ValueError as error:
        problems.append(Problem(kind=ProblemKind.BAD_PAYLOAD, detail=str(error)))
        dyns = ()
    dyn_ids = {str(dyn.id) for dyn in dyns}
    for dyn in dyns:
        if dyn.supersedes is not None and str(dyn.supersedes) not in dyn_ids:
            problems.append(
                Problem(
                    kind=ProblemKind.DANGLING_SUPERSEDE,
                    detail=f"dyn {dyn.id!r} supersedes missing {dyn.supersedes!r}",
                )
            )
        if str(dyn.static_turn_id) not in turn_ids:
            problems.append(
                Problem(
                    kind=ProblemKind.DYN_WITHOUT_TURN,
                    detail=f"dyn {dyn.id!r} points to missing turn {dyn.static_turn_id!r}",
                )
            )

    try:
        pins = pins_from(records, session.id)
    except ValueError as error:
        problems.append(Problem(kind=ProblemKind.BAD_PAYLOAD, detail=str(error)))
        pins = ()
    pin_ids = {str(pin.id) for pin in pins}
    for pin in pins:
        if pin.supersedes is not None and str(pin.supersedes) not in pin_ids:
            problems.append(
                Problem(
                    kind=ProblemKind.DANGLING_SUPERSEDE,
                    detail=f"pin {pin.id!r} supersedes missing {pin.supersedes!r}",
                )
            )

    if session.context_mode is ContextMode.STATIC:
        if any(record.kind == DYN for record in records):
            problems.append(
                Problem(
                    kind=ProblemKind.DYN_IN_STATIC,
                    detail="static session must not contain dyn records",
                )
            )
    else:
        active = active_dyn(records, session.id)
        by_turn: dict[str, int] = {}
        for dyn in active:
            by_turn[str(dyn.static_turn_id)] = by_turn.get(str(dyn.static_turn_id), 0) + 1
        for turn in turns:
            count = by_turn.get(str(turn.id), 0)
            if count == 0:
                problems.append(
                    Problem(
                        kind=ProblemKind.DYN_MISSING,
                        detail=f"dynamic turn {turn.id!r} has no active summary",
                    )
                )
            elif count > 1:
                problems.append(
                    Problem(
                        kind=ProblemKind.DYN_DUPLICATE,
                        detail=f"dynamic turn {turn.id!r} has {count} active summaries",
                    )
                )

    for record in records:
        if record.kind == PIN and not isinstance(record.payload.get("text"), str):
            problems.append(
                Problem(
                    kind=ProblemKind.BAD_PAYLOAD,
                    detail=f"pin record seq {record.seq} has no text",
                )
            )

    return tuple(problems)


__all__ = ["verify"]

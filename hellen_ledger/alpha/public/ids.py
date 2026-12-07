"""Идентификаторы летописи."""

from __future__ import annotations

from typing import NewType

SessionId = NewType("SessionId", str)
TurnId = NewType("TurnId", str)
DynId = NewType("DynId", str)
PinId = NewType("PinId", str)
EffectId = NewType("EffectId", str)
SummaryId = NewType("SummaryId", str)
ClientId = NewType("ClientId", str)

__all__ = [
    "ClientId",
    "DynId",
    "EffectId",
    "PinId",
    "SessionId",
    "SummaryId",
    "TurnId",
]

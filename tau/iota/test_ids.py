"""tau/iota: идентификаторы летописи."""

from __future__ import annotations

from hellen_ledger.psi.contracts.iota import (
    new_client_id,
    new_dyn_id,
    new_effect_id,
    new_pin_id,
    new_session_id,
    new_summary_id,
    new_turn_id,
)


def test_ids_have_prefixes_and_are_unique() -> None:
    assert str(new_session_id()).startswith("s_")
    assert str(new_turn_id()).startswith("t_")
    assert str(new_dyn_id()).startswith("d_")
    assert str(new_pin_id()).startswith("p_")
    assert str(new_effect_id()).startswith("e_")
    assert str(new_summary_id()).startswith("sum_")
    assert str(new_client_id()).startswith("c_")
    assert new_session_id() != new_session_id()

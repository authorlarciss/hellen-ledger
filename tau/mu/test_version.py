"""tau/mu: версия пакета читается из контракта и с корня пакета."""

from __future__ import annotations

import hellen_ledger
from hellen_ledger.psi.contracts.mu import CONTRACT_VERSION, __version__


def test_version() -> None:
    assert __version__


def test_contract_version() -> None:
    assert CONTRACT_VERSION == 1


def test_package_root_exports_version() -> None:
    assert hellen_ledger.__version__ == __version__

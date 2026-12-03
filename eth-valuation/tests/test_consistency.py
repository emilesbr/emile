"""Contrôles de cohérence : cas conformes, cas en échec, cas non vérifiables."""
import numpy as np
import pandas as pd

from eth_valuation import config
from eth_valuation.pipeline import checks


def frame(start="2021-07-01", days=120, iss=13_000.0, burn_after=4_000.0):
    d = pd.date_range(start, periods=days, tz="UTC", name="date")
    burn = np.where(d >= config.EIP1559, burn_after, 0.0)
    supply = 1.16e8 + np.cumsum(iss - burn)
    return pd.DataFrame({"date": d, "issuance_eth": iss, "burn_eth": burn, "supply_eth": supply,
                         "blob_count": np.where(d >= config.DENCUN, 3.0, 0.0),
                         "blob_fees_eth": np.where(d >= config.DENCUN, 0.1, 0.0)})


def test_supply_identity_ok():
    assert checks.supply_identity(frame()).status == "ok"


def test_supply_identity_detects_inconsistent_burn():
    df = frame()
    df.loc[df.date >= config.EIP1559, "burn_eth"] *= 2  # burn faux : identité violée
    assert checks.supply_identity(df).status == "echec"


def test_supply_identity_not_verifiable_without_burn():
    df = frame().drop(columns="burn_eth")
    assert checks.supply_identity(df).status == "non_verifiable"


def test_supply_identity_fails_pre1559_even_without_burn():
    df = frame(start="2021-01-01", days=200).drop(columns="burn_eth")
    df.loc[df.date < config.EIP1559, "supply_eth"] += np.arange((df.date < config.EIP1559).sum()) * 500
    assert checks.supply_identity(df).status == "echec"


def test_burn_zero_before_1559():
    df = frame()
    assert checks.zero_before(df, "burn_eth", config.EIP1559, "EIP-1559").status == "ok"
    df.loc[0, "burn_eth"] = 1.0
    assert checks.zero_before(df, "burn_eth", config.EIP1559, "EIP-1559").status == "echec"


def test_blobs_zero_before_dencun():
    df = frame(start="2024-02-01", days=90)
    assert checks.zero_before(df, "blob_count", config.DENCUN, "Dencun").status == "ok"
    df.loc[0, "blob_count"] = 2.0
    assert checks.zero_before(df, "blob_count", config.DENCUN, "Dencun").status == "echec"


def test_missing_column_is_not_verifiable_not_ok():
    df = frame().assign(blob_count=np.nan)
    assert checks.zero_before(df, "blob_count", config.DENCUN, "Dencun").status == "non_verifiable"

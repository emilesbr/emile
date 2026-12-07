"""Connecteurs testés sur des réponses réelles mises en cache (tests/fixtures, 2026-12-03)."""
import json
from pathlib import Path

import pandas as pd
import pytest

from eth_valuation import config
from eth_valuation.cache import Dataset
from eth_valuation.connectors import coinmetrics, defillama, growthepie, keyed, mevboost

FX = Path(__file__).parent / "fixtures"


def load(name):
    return json.loads((FX / name).read_text())


def test_coinmetrics_api_page_parsed_with_status():
    df = coinmetrics.parse_api_page(load("coinmetrics_api_page.json"))
    assert list(df.date.dt.strftime("%Y-%m-%d")) == ["2026-11-29", "2026-11-30"]
    assert str(df.date.dt.tz) == "UTC"
    assert df.PriceUSD.iloc[1] == pytest.approx(1664.4500970076)
    assert df.SplyCur.dtype == "float64"
    assert (df["FlowInExNtv-status"] == "flash").all()
    assert "asset" not in df and "FlowInExNtv-status-time" not in df


def test_coinmetrics_csv_parsed():
    df = coinmetrics.parse_csv((FX / "coinmetrics_eth_sample.csv").read_text())
    assert len(df) == 3
    assert set(coinmetrics.METRICS) <= set(df.columns)
    assert df.date.is_monotonic_increasing


def test_coinmetrics_resume_from_flash_and_revision_window():
    d = pd.date_range("2026-01-01", periods=30, tz="UTC")
    cached = pd.DataFrame({"date": d, "SplyExNtv-status": ["reviewed"] * 30})
    assert coinmetrics.resume_from(cached) == d[-1] - pd.Timedelta(days=7)
    cached.loc[5, "SplyExNtv-status"] = "flash"
    assert coinmetrics.resume_from(cached) == d[5]
    assert coinmetrics.resume_from(pd.DataFrame()) == config.START


def test_coinmetrics_load_never_mixes_api_and_csv(tmp_path, monkeypatch):
    api = Dataset("cm_api", "x", root=tmp_path)
    csv = Dataset("cm_csv", "x", root=tmp_path)
    days = pd.date_range("2026-01-01", periods=3, tz="UTC")
    api.merge_write(pd.DataFrame({"date": days[1:], "SplyExNtv": [1.0, 2.0]}), "test")
    csv.merge_write(pd.DataFrame({"date": days, "SplyExNtv": [9.0, 9.0, 9.0]}), "test")
    monkeypatch.setattr(coinmetrics, "API_DS", api)
    monkeypatch.setattr(coinmetrics, "CSV_DS", csv)
    df, src = coinmetrics.load()
    assert src == "api" and len(df) == 2 and (df.SplyExNtv != 9.0).all()


def test_defillama_tvl_and_stablecoins():
    tvl = defillama.parse_tvl(load("defillama_tvl.json"))
    assert list(tvl.columns) == ["date", "defi_tvl_usd"] and len(tvl) == 3
    assert (tvl.date.dt.hour == 0).all()
    st = defillama.parse_stablecoins(load("defillama_stablecoins.json"))
    raw = load("defillama_stablecoins.json")[-1]["totalCirculatingUSD"]
    assert st.stablecoins_usd.iloc[-1] == pytest.approx(sum(raw.values()))


def test_growthepie_export_and_l2_aggregate_excludes_ethereum():
    df = growthepie.parse_export(load("growthepie_txcount.json"))
    agg = growthepie.aggregate_l2(df)
    l2 = df[df.origin_key != "ethereum"].value.sum()
    assert agg.l2_txcount.iloc[0] == pytest.approx(l2)
    assert agg.l2_chains_reporting.iloc[0] == 2  # arbitrum + base


def test_relay_page_and_daily_mev_dedup():
    page = mevboost.parse_page(load("relay_flashbots.json"), "flashbots")
    assert len(page) == 2 and page.value_wei.map(int).gt(0).all()
    dup = page.assign(relay="ultrasound")  # même bloc livré par deux relays
    daily = mevboost.daily_mev([page, dup])
    assert daily.mev_relay_blocks.sum() == 2
    assert daily.mev_relay_eth.sum() == pytest.approx(page.value_wei.map(int).sum() / 1e18)


def test_relay_fetch_recent_and_backward_resume(tmp_path, monkeypatch):
    """Faux relay de 10 slots (100..109), pages de 3 : reprise vers le passé puis vers le présent."""
    chain = {"tip": 109}

    def fake(url, params=None, **_):
        top = min(chain["tip"], params.get("cursor", chain["tip"]))
        slots = [s for s in range(top, max(99, top - params["limit"]), -1)]
        return [{"slot": str(s), "block_number": str(s), "block_hash": f"0x{s}", "value": "10"}
                for s in slots]

    monkeypatch.setattr(mevboost, "get_json", fake)
    monkeypatch.setattr(mevboost, "PAGE", 3)
    monkeypatch.setattr(mevboost, "dataset", lambda r: Dataset("mev", r, ("slot", "block_hash"), tmp_path))
    assert len(mevboost.fetch_relay("flashbots", max_pages=2)) == 6           # 109..104
    assert len(mevboost.fetch_relay("flashbots", max_pages=10)) == 10         # reprise : ..100
    chain["tip"] = 114                                                        # 5 nouveaux slots
    out = mevboost.fetch_recent("flashbots")
    assert sorted(out.slot) == list(range(100, 115))


def test_slot_to_date_merge_slot():
    # Slot 4 700 013 = premier slot post-Merge, 2022-09-15 06:42:59 UTC
    assert mevboost.slot_to_date(pd.Series([4700013])).iloc[0] == pd.Timestamp("2022-09-15", tz="UTC")


def test_keyed_sources_stop_without_key(monkeypatch):
    for v in ("DUNE_API_KEY", "BEACONCHAIN_API_KEY", "ETH_BEACON_URL"):
        monkeypatch.delenv(v, raising=False)
    with pytest.raises(config.MissingCredential, match="dune"):
        keyed.require("dune")
    assert keyed.status()["beacon"]["available"] is False


def test_cache_merge_is_idempotent_and_resumable(tmp_path):
    ds = Dataset("src", "x", root=tmp_path)
    days = pd.date_range("2026-01-01", periods=4, tz="UTC")
    ds.merge_write(pd.DataFrame({"date": days[:3], "v": [1.0, 2.0, 3.0]}), "a")
    ds.merge_write(pd.DataFrame({"date": days[:3], "v": [1.0, 2.0, 3.0]}), "a")
    assert len(ds.read()) == 3
    ds.merge_write(pd.DataFrame({"date": days[2:], "v": [30.0, 4.0]}), "b")  # révision + suite
    out = ds.read()
    assert list(out.v) == [1.0, 2.0, 30.0, 4.0]
    assert ds.meta()["last_date"] == "2026-01-04" and ds.meta()["origin"] == "b"
    assert "extracted_at" in ds.meta()

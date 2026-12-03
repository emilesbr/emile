"""Connecteur RPC : formule du prix du blob gas, agrégation journalière, reprise."""
import json
from pathlib import Path

import pandas as pd
import pytest

from eth_valuation.connectors import rpc

FX = json.loads((Path(__file__).parent / "fixtures" / "rpc_blocks_feehistory.json").read_text())


def test_fake_exponential_basics():
    assert rpc.fake_exponential(1, 0, 3_338_477) == 1          # excès nul → prix minimal
    assert rpc.blob_base_fee(0, 1_710_338_135) == 1
    assert rpc.blob_base_fee(10**9, 1_700_000_000) == 0          # avant Cancun : pas de blobs
    # croissance exponentielle : e^(x/f) à moins de 0,1 % pour un facteur assez grand
    import math
    got = rpc.fake_exponential(10**12, 5_000_000, 3_338_477)
    assert got == pytest.approx(10**12 * math.exp(5_000_000 / 3_338_477), rel=1e-3)


def test_blob_schedule_follows_forks():
    x = 20_000_000
    assert rpc.blob_base_fee(x, 1_710_338_135) == rpc.fake_exponential(1, x, 3_338_477)   # Cancun
    assert rpc.blob_base_fee(x, 1_764_798_551) == rpc.fake_exponential(1, x, 5_007_716)   # Osaka = Prague
    assert rpc.blob_base_fee(x, 1_765_290_071) == rpc.fake_exponential(1, x, 8_346_193)   # BPO1
    assert rpc.blob_base_fee(x, 1_767_747_671) == rpc.fake_exponential(1, x, 11_684_671)  # BPO2


def test_blob_fee_matches_node_feehistory_on_real_blocks():
    fh = FX["feeHistory"]
    oldest = int(fh["oldestBlock"], 16)
    blocks = [rpc.parse_block(x["result"]) for x in FX["blocks"]]
    for b in blocks:
        expected = int(fh["baseFeePerBlobGas"][b["number"] - oldest], 16)
        assert rpc.blob_base_fee(b["excess_blob_gas"], b["timestamp"]) == expected


def test_daily_aggregation_exact_products():
    blocks = [rpc.parse_block(x["result"]) for x in FX["blocks"]]
    d = rpc.daily_from_blocks(blocks)
    burn = sum(b["base_fee_wei"] * b["gas_used"] for b in blocks) / 10**18
    assert d.burn_base_eth.sum() == pytest.approx(burn, rel=1e-12)
    assert d.rpc_blocks.sum() == 3
    assert d.withdrawals_eth.sum() == pytest.approx(sum(b["withdrawals_gwei"] for b in blocks) / 1e9)


def test_load_daily_flags_incomplete_days(tmp_path, monkeypatch):
    monkeypatch.setattr(rpc, "CHUNK_DIR", tmp_path)
    day = pd.Timestamp("2025-01-01", tz="UTC")
    common = dict(gas_used=1.0, gas_limit_sum=1.0, burn_base_eth=1.0, blob_fees_eth=0.0,
                  blob_gas_used=0.0, withdrawals_eth=0.0, withdrawals_n=0)
    pd.DataFrame([{"date": day, "rpc_blocks": 10, "first_block": 0, "last_block": 9, **common}]
                 ).to_parquet(tmp_path / "000000000.parquet")
    # paquet 10..19 manquant ; 20..29 présent → le jour a un trou
    pd.DataFrame([{"date": day, "rpc_blocks": 10, "first_block": 20, "last_block": 29, **common}]
                 ).to_parquet(tmp_path / "000000020.parquet")
    out = rpc.load_daily()
    assert len(out) == 1 and not out.rpc_complete.iloc[0] and out.burn_base_eth.iloc[0] == 2.0

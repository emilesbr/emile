"""Assemble ``data/processed/eth_daily.parquet`` : une ligne par jour UTC.

Unités : ETH ou gas ; USD seulement pour le prix et pour les grandeurs dont
l'USD est l'unité naturelle (stablecoins) ou celle de la source (TVL, gardée
en USD *et* convertie en ETH-équivalent).

Les colonnes des sources à clé absentes sont présentes mais vides : le schéma
reste stable, et ``QUALITY.md`` signale le trou au lieu de le masquer.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .. import config
from ..connectors import coinmetrics, defillama, growthepie, mevboost, rpc

CM_RENAME = {
    "PriceUSD": "price_usd", "AdrActCnt": "active_addresses", "TxCnt": "tx_count",
    "TxTfrCnt": "transfer_count", "FeeTotNtv": "fees_total_eth", "IssTotNtv": "issuance_eth",
    "SplyCur": "supply_eth", "SplyExNtv": "supply_exchanges_eth",
    "FlowInExNtv": "flow_in_ex_eth", "FlowOutExNtv": "flow_out_ex_eth", "BlkCnt": "block_count",
}

# Colonnes attendues des sources à clé (vides tant que la source manque)
KEYED_COLUMNS = {
    "burn_eth": "rpc", "tips_eth": "rpc + coinmetrics",
    "gas_used": "rpc", "gas_limit_mean": "rpc",
    "blob_count": "rpc", "blob_gas_used": "rpc", "blob_fees_eth": "rpc",
    "staked_eth": "beacon|dune", "validators_active": "beacon",
    "entry_queue": "beacon", "exit_queue": "beacon", "staking_apr": "beacon",
    "mev_eth": "dune", "econ_volume_adj_eth": "dune|bigquery",
}

SOURCES: dict[str, str] = {}  # colonne -> provenance, rempli par build()


def _mark(cols, origin):
    for c in cols:
        SOURCES[c] = origin


def clean_spikes(s: pd.Series, k: float = 4.0, window: int = 90) -> pd.Series:
    """Filtre de la v1 : > k × médiane mobile centrée 90 j → NaN, puis interpolation."""
    med = s.rolling(window, min_periods=30, center=True).median()
    out = s.mask(s > k * med)
    return out.interpolate(limit_area="inside")


def _add_rpc(d: pd.DataFrame) -> pd.DataFrame:
    """Burn, gas, blobs, retraits depuis le RPC ; burn implicite avant l'historique RPC.

    - Jour RPC retenu seulement s'il est complet (aucun paquet manquant ET autant
      de blocs que Coin Metrics).
    - ``burn_eth`` : 0 avant EIP-1559 (mécanisme inexistant) ; burn implicite
      Coin Metrics entre EIP-1559 et le premier jour RPC complet
      (``burn_from_rpc`` = 0) ; RPC ensuite (``burn_from_rpc`` = 1).
    """
    daily = rpc.load_daily()
    if daily.empty:
        return d
    daily = daily.set_index("date")
    ok = daily.rpc_complete & (daily.rpc_blocks == d.block_count.reindex(daily.index))
    r = daily[ok]
    d["gas_used"] = r.gas_used
    d["gas_limit_mean"] = r.gas_limit_sum / r.rpc_blocks
    d["burn_base_eth"] = r.burn_base_eth
    d["blob_gas_used"] = r.blob_gas_used
    d["blob_count"] = r.blob_gas_used / rpc.GAS_PER_BLOB
    d["blob_fees_eth"] = r.blob_fees_eth
    d["withdrawals_eth"] = r.withdrawals_eth
    _mark(["gas_used", "gas_limit_mean", "burn_base_eth", "blob_gas_used", "blob_count",
           "blob_fees_eth", "withdrawals_eth"], "rpc (jours complets depuis le bloc 15 500 000)")

    from_rpc = d.burn_base_eth.notna()
    first_rpc = d.index[from_rpc].min() if from_rpc.any() else None
    d["burn_eth"] = np.nan
    d.loc[d.index < config.EIP1559, "burn_eth"] = 0.0
    implied = (d.index >= config.EIP1559) & ((d.index < first_rpc) if first_rpc is not None else True)
    d.loc[implied, "burn_eth"] = d.loc[implied, "burn_implied_eth"]
    d.loc[from_rpc, "burn_eth"] = d.burn_base_eth + d.blob_fees_eth
    d["burn_from_rpc"] = from_rpc.astype("float64")
    _mark(["burn_eth"], "0 avant EIP-1559 ; burn implicite Coin Metrics jusqu'au 1er jour RPC ; rpc ensuite")
    _mark(["burn_from_rpc"], "indicateur (1 = burn mesuré par le RPC)")
    return d


def build() -> pd.DataFrame:
    SOURCES.clear()
    cm, cm_src = coinmetrics.load()
    cm = cm.rename(columns=CM_RENAME).set_index("date").sort_index()
    _mark(cm.columns, f"coinmetrics_{cm_src}")

    idx = pd.date_range(cm.index.min(), cm.index.max(), freq="D", tz="UTC", name="date")
    d = cm.reindex(idx)

    # Burn implicite (diagnostic, PAS la variable burn) : émission − Δoffre
    d["burn_implied_eth"] = d.issuance_eth - d.supply_eth.diff()
    _mark(["burn_implied_eth"], "dérivé coinmetrics (émission − Δoffre)")
    d["active_addresses_clean"] = clean_spikes(d.active_addresses)
    _mark(["active_addresses_clean"], "dérivé (filtre v1 : 4× médiane 90 j)")

    if defillama.TVL_DS.exists():
        tvl = defillama.TVL_DS.read().set_index("date")
        d = d.join(tvl, how="left")
        d["defi_tvl_eth"] = d.defi_tvl_usd / d.price_usd
        _mark(["defi_tvl_usd"], "defillama")
        _mark(["defi_tvl_eth"], "dérivé (defillama / prix)")
    if defillama.STABLE_DS.exists():
        d = d.join(defillama.STABLE_DS.read().set_index("date"), how="left")
        _mark(["stablecoins_usd"], "defillama")
    if growthepie.DS.exists():
        l2 = growthepie.aggregate_l2(growthepie.DS.read()).set_index("date")
        d = d.join(l2, how="left")
        _mark(l2.columns, "growthepie")
    relay_frames = [mevboost.dataset(r).read() for r in mevboost.RELAYS]
    relay_frames = [f for f in relay_frames if not f.empty]
    if relay_frames:
        mev = mevboost.daily_mev(relay_frames).set_index("date")
        d = d.join(mev, how="left")
        d["mev_relay_block_share"] = d.mev_relay_blocks / d.block_count
        _mark(mev.columns, "relays mev-boost (minorant : historique variable selon le relay)")
        _mark(["mev_relay_block_share"], "dérivé (blocs couverts par les relays / blocs)")

    d = _add_rpc(d)

    for c, origin in KEYED_COLUMNS.items():
        if c not in d:
            d[c] = np.nan
            SOURCES[c] = f"MANQUANT ({origin})"

    d = d.astype({c: "float64" for c in d.columns if d[c].dtype != "float64"})
    return d.reset_index()


def write(df: pd.DataFrame | None = None) -> pd.DataFrame:
    df = build() if df is None else df
    config.PROCESSED.mkdir(parents=True, exist_ok=True)
    df.to_parquet(config.PROCESSED / "eth_daily.parquet", index=False)
    return df

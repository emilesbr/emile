"""Nœud d'exécution JSON-RPC : burn, gas, blobs, retraits de staking par jour.

Schéma vérifié par appel réel le 2026-12-03 sur ``ethereum-rpc.publicnode.com``
(sans clé ; ``ETH_RPC_URL`` permet d'en choisir un autre) :
- ``eth_getBlockByNumber(n, false)`` → ``baseFeePerGas``, ``gasUsed``,
  ``gasLimit``, ``blobGasUsed``, ``excessBlobGas``, ``timestamp``,
  ``withdrawals`` (montants en gwei). Lots de 100 requêtes : ~0,8 s.
- ``eth_feeHistory`` refuse les blocs anciens sur ce nœud (« Archive requests
  require a personal token ») : le prix du blob gas est donc recalculé depuis
  ``excessBlobGas`` (voir ``blob_base_fee``), et vérifié contre
  ``eth_feeHistory`` sur les blocs récents (test d'intégration).
- **Historique élagué** : ce nœud refuse les blocs antérieurs à 15 500 000
  (« pruned history unavailable », ≈ 2022-09-07). Avant, le burn vient de
  l'identité d'offre Coin Metrics (``burn_implied_eth``), validée sur la
  période commune.

Définitions (par bloc, sommées par jour UTC) :
- ``burn_base_eth`` = baseFeePerGas × gasUsed (EIP-1559)
- ``blob_fees_eth`` = prix du blob gas × blobGasUsed (brûlés aussi, EIP-4844)
- ``burn_eth`` = burn_base_eth + blob_fees_eth
- ``blob_count`` = blobGasUsed / 131 072 (GAS_PER_BLOB)
- ``withdrawals_eth`` : retraits de la couche consensus (Shapella, avril 2023)

Extraction par paquets de ``CHUNK`` blocs, un fichier d'agrégats journaliers
par paquet complet : relancer saute les paquets faits (reprise), plusieurs
processus peuvent se partager les paquets (``worker``/``workers``).
"""
from __future__ import annotations

import os
import time

import pandas as pd
import requests

from .. import config
from ..http import UA

DEFAULT_RPC = "https://ethereum-rpc.publicnode.com"
FIRST_AVAILABLE = 15_500_000
CHUNK = 10_000
BATCH = 100
GAS_PER_BLOB = 131_072
WEI = 10**18
GWEI = 10**9

CHUNK_DIR = config.RAW / "rpc" / "chunks"


def rpc_url() -> str:
    return os.environ.get("ETH_RPC_URL", "").strip() or DEFAULT_RPC


def _post(payload, retries: int = 6):
    for attempt in range(retries + 1):
        try:
            r = requests.post(rpc_url(), json=payload, timeout=120,
                              headers={"User-Agent": UA, "Content-Type": "application/json"})
            if r.status_code == 200:
                return r.json()
            if attempt == retries:
                r.raise_for_status()
        except (requests.ConnectionError, requests.Timeout):
            if attempt == retries:
                raise
        time.sleep(min(60, 2 ** attempt))
    raise RuntimeError("inatteignable")


def head_block() -> int:
    """Dernier bloc finalisé (évite les réorganisations)."""
    r = _post({"jsonrpc": "2.0", "id": 1, "method": "eth_getBlockByNumber",
               "params": ["finalized", False]})
    return int(r["result"]["number"], 16)


def parse_block(b: dict) -> dict:
    h = lambda k: int(b[k], 16) if b.get(k) is not None else 0  # noqa: E731
    return {
        "number": h("number"), "timestamp": h("timestamp"),
        "base_fee_wei": h("baseFeePerGas"), "gas_used": h("gasUsed"), "gas_limit": h("gasLimit"),
        "blob_gas_used": h("blobGasUsed"), "excess_blob_gas": h("excessBlobGas"),
        "withdrawals_gwei": sum(int(w["amount"], 16) for w in b.get("withdrawals") or []),
        "withdrawals_n": len(b.get("withdrawals") or []),
    }


def fetch_blocks(start: int, end: int) -> list[dict]:
    """Blocs [start, end) par lots ; échoue si un bloc manque (pas de trou silencieux)."""
    out = []
    for s in range(start, end, BATCH):
        batch = [{"jsonrpc": "2.0", "id": n, "method": "eth_getBlockByNumber", "params": [hex(n), False]}
                 for n in range(s, min(s + BATCH, end))]
        res = _post(batch)
        if isinstance(res, dict):  # erreur globale renvoyée hors tableau
            raise RuntimeError(f"RPC : {res.get('error')}")
        for x in res:
            if "result" not in x or x["result"] is None:
                raise RuntimeError(f"RPC bloc {x.get('id')} : {x.get('error')}")
            out.append(parse_block(x["result"]))
    return out


# Calendrier des paramètres blobs, lu dans go-ethereum (params/chainspecs/mainnet.json
# et consensus/misc/eip4844/eip4844.go, branche master, 2026-12-03). Osaka n'a pas
# d'entrée propre : geth garde la configuration Prague jusqu'à BPO1.
BLOB_SCHEDULE = [  # (timestamp d'activation, baseFeeUpdateFraction)
    (1767747671, 11_684_671),  # BPO2   2026-01-07 01:01:11 UTC
    (1765290071, 8_346_193),   # BPO1   2025-12-09 14:21:11 UTC
    (1746612311, 5_007_716),   # Prague 2025-05-07 10:05:11 UTC (et Osaka)
    (1710338135, 3_338_477),   # Cancun 2024-03-13 13:55:35 UTC
]
MIN_BLOB_BASE_FEE = 1


def fake_exponential(factor: int, numerator: int, denominator: int) -> int:
    """Transcription exacte de fakeExponential (EIP-4844, geth)."""
    output, accum, i = 0, factor * denominator, 1
    while accum > 0:
        output += accum
        accum = accum * numerator // denominator // i
        i += 1
    return output // denominator


def blob_base_fee(excess_blob_gas: int, timestamp: int) -> int:
    for t, fraction in BLOB_SCHEDULE:
        if timestamp >= t:
            return fake_exponential(MIN_BLOB_BASE_FEE, excess_blob_gas, fraction)
    return 0  # avant Cancun : pas de blobs


def daily_from_blocks(blocks: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(blocks)
    df["date"] = pd.to_datetime(df.timestamp, unit="s", utc=True).dt.floor("D")
    # produits en entiers Python (exacts), puis ETH
    df["burn_base_eth"] = [bf * g / WEI for bf, g in zip(df.base_fee_wei.map(int), df.gas_used.map(int))]
    df["blob_fees_eth"] = [blob_base_fee(int(x), int(t)) * int(bg) / WEI if bg else 0.0
                           for x, t, bg in zip(df.excess_blob_gas, df.timestamp, df.blob_gas_used)]
    df["withdrawals_eth"] = df.withdrawals_gwei / GWEI
    g = df.groupby("date")
    return pd.DataFrame({
        "rpc_blocks": g.size(), "first_block": g.number.min(), "last_block": g.number.max(),
        "gas_used": g.gas_used.sum().astype("float64"),
        "gas_limit_sum": g.gas_limit.sum().astype("float64"),
        "burn_base_eth": g.burn_base_eth.sum(), "blob_fees_eth": g.blob_fees_eth.sum(),
        "blob_gas_used": g.blob_gas_used.sum().astype("float64"),
        "withdrawals_eth": g.withdrawals_eth.sum(), "withdrawals_n": g.withdrawals_n.sum(),
    }).reset_index()


def chunk_path(start: int):
    return CHUNK_DIR / f"{start:09d}.parquet"


def process_chunk(start: int) -> pd.DataFrame:
    end = start + CHUNK
    daily = daily_from_blocks(fetch_blocks(start, end))
    CHUNK_DIR.mkdir(parents=True, exist_ok=True)
    tmp = chunk_path(start).with_suffix(".tmp")
    daily.to_parquet(tmp, index=False)
    tmp.replace(chunk_path(start))  # écriture atomique : un paquet est complet ou absent
    return daily


def backfill(worker: int = 0, workers: int = 1, first: int = FIRST_AVAILABLE) -> None:
    head = head_block()
    starts = range(first, head - CHUNK + 1, CHUNK)  # paquets complets seulement
    todo = [s for i, s in enumerate(starts) if i % workers == worker and not chunk_path(s).exists()]
    print(f"[rpc w{worker}] {len(todo)} paquets à faire jusqu'au bloc {head}", flush=True)
    for k, s in enumerate(todo, 1):
        process_chunk(s)
        if k % 10 == 0:
            print(f"[rpc w{worker}] {k}/{len(todo)} (bloc {s})", flush=True)
    print(f"[rpc w{worker}] TERMINÉ", flush=True)


def load_daily() -> pd.DataFrame:
    """Somme des paquets par jour ; ``rpc_blocks`` permet d'écarter les jours incomplets."""
    files = sorted(CHUNK_DIR.glob("*.parquet"))
    if not files:
        return pd.DataFrame()
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    agg = df.groupby("date").agg({
        "rpc_blocks": "sum", "first_block": "min", "last_block": "max", "gas_used": "sum",
        "gas_limit_sum": "sum", "burn_base_eth": "sum", "blob_fees_eth": "sum",
        "blob_gas_used": "sum", "withdrawals_eth": "sum", "withdrawals_n": "sum"})
    # un jour n'est complet que si tous ses blocs sont là (pas de paquet manquant au milieu)
    agg["rpc_complete"] = (agg.last_block - agg.first_block + 1) == agg.rpc_blocks
    return agg.reset_index()

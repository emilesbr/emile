"""DefiLlama : TVL DeFi d'Ethereum et capitalisation des stablecoins sur Ethereum.

Schémas vérifiés par appel test le 2026-12-03 :
- ``api.llama.fi/v2/historicalChainTvl/Ethereum`` → ``[{"date": epoch_s, "tvl": usd}]``
- ``stablecoins.llama.fi/stablecoincharts/Ethereum`` →
  ``[{"date": "epoch_s", "totalCirculating": {"peggedUSD": .., "peggedEUR": ..}, ...}]``

Unités : les deux séries sont en USD à la source. La TVL est convertie en ETH
dans le pipeline (division par le prix du jour). Les stablecoins restent en
USD, leur unité naturelle : les convertir en ETH réintroduirait le prix dans
une variable explicative.
Limite : la TVL agrégée de DefiLlama mêle tous les actifs (pas seulement l'ETH
bloqué) et suit la méthodologie par défaut du site (hors double comptage).
Les deux sources sont publiques, sans pagination ni clé : une extraction
complète remplace le cache (fusion idempotente par date).
"""
from __future__ import annotations

import pandas as pd

from ..cache import Dataset, to_utc_day
from ..http import get_json

TVL_URL = "https://api.llama.fi/v2/historicalChainTvl/Ethereum"
STABLE_URL = "https://stablecoins.llama.fi/stablecoincharts/Ethereum"

TVL_DS = Dataset("defillama", "tvl_ethereum")
STABLE_DS = Dataset("defillama", "stablecoins_ethereum")


def parse_tvl(payload: list) -> pd.DataFrame:
    df = pd.DataFrame(payload)
    df["date"] = to_utc_day(df["date"].astype("int64"), unit="s")
    return df.rename(columns={"tvl": "defi_tvl_usd"})[["date", "defi_tvl_usd"]]


def parse_stablecoins(payload: list) -> pd.DataFrame:
    rows = []
    for r in payload:
        circ = r.get("totalCirculatingUSD") or r.get("totalCirculating") or {}
        rows.append({"date": int(r["date"]),
                     "stablecoins_usd": float(sum(v for v in circ.values() if v is not None))})
    df = pd.DataFrame(rows)
    df["date"] = to_utc_day(df["date"], unit="s")
    return df


def fetch_tvl() -> pd.DataFrame:
    return TVL_DS.merge_write(parse_tvl(get_json(TVL_URL)), origin=TVL_URL)


def fetch_stablecoins() -> pd.DataFrame:
    return STABLE_DS.merge_write(parse_stablecoins(get_json(STABLE_URL)), origin=STABLE_URL)

"""growthepie : activité et TVL des L2 (et d'Ethereum L1 pour contrôle).

Schéma vérifié par appel test le 2026-12-03 :
``api.growthepie.com/v1/export/<metric>.json`` →
``[{"metric_key", "origin_key", "date": "YYYY-MM-DD", "value"}]``, historique
complet par chaîne (``fundamentals.json`` ne couvre que 90 jours ; les chemins
``/v1/metrics/…``, ``/v1/chains/…`` et ``fundamentals_full.json`` répondent 403).

Agrégats produits : somme sur toutes les chaînes sauf ``ethereum`` :
- ``l2_txcount`` (transactions), ``l2_daa`` (adresses actives quotidiennes,
  double comptage possible entre L2), ``l2_tvl_usd`` et ``l2_tvl_eth`` (valeur
  sécurisée sur les L2, les deux fournies par growthepie). La liste des chaînes suivies par growthepie évolue :
  le total est un minorant de l'activité L2 réelle.
"""
from __future__ import annotations

import pandas as pd

from ..cache import Dataset, to_utc_day
from ..http import get_json

BASE = "https://api.growthepie.com/v1/export/{metric}.json"
METRICS = {"txcount": "l2_txcount", "daa": "l2_daa", "tvl": "l2_tvl_usd"}
# l'export « tvl » contient aussi la clé « tvl_eth » (TVL en ETH-équivalent, fournie par growthepie)
OUTPUT = {**METRICS, "tvl_eth": "l2_tvl_eth"}

DS = Dataset("growthepie", "export_by_chain", keys=("date", "origin_key", "metric_key"))


def parse_export(payload: list) -> pd.DataFrame:
    df = pd.DataFrame(payload)[["metric_key", "origin_key", "date", "value"]]
    df["date"] = to_utc_day(df["date"])
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    return df


def fetch() -> pd.DataFrame:
    frames = [parse_export(get_json(BASE.format(metric=m), timeout=300)) for m in METRICS]
    return DS.merge_write(pd.concat(frames, ignore_index=True),
                          origin=", ".join(BASE.format(metric=m) for m in METRICS))


def aggregate_l2(df: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par jour : sommes L2 (hors ``ethereum``) et nombre de chaînes."""
    l2 = df[df.origin_key != "ethereum"]
    wide = l2.pivot_table(index="date", columns="metric_key", values="value", aggfunc="sum")
    wide = wide.rename(columns=OUTPUT)
    wide["l2_chains_reporting"] = (l2[l2.metric_key == "txcount"]
                                   .groupby("date").origin_key.nunique())
    return wide.reset_index()

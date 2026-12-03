"""Coin Metrics Community : API v4 (principale) et CSV GitHub (repli).

Schéma vérifié par appel test le 2026-12-03 :
``GET community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=eth&metrics=...``
→ ``{"data": [{"asset", "time", <métrique>: "<texte>"}...], "next_page_url"}``.
Toutes les métriques de la v1 sont servies sans clé. ``TxTfrValAdjNtv`` /
``TxTfrValNtv`` (volume économique) sont refusées en accès Community
(HTTP 403 « not available with supplied credentials ») : elles viennent
d'une autre source.

Les métriques « exchanges » portent un statut ``flash`` (provisoire) ou
``reviewed``. Constaté le 2026-12-03 : en accès Community, *tous* les jours
depuis 2015 sont ``flash`` — chaque extraction repart donc du début (une seule
page d'environ 4 000 lignes), ce qui garantit de capter les révisions.
"""
from __future__ import annotations

import io

import pandas as pd

from .. import config
from ..cache import Dataset, to_utc_day
from ..http import get_json

API = "https://community-api.coinmetrics.io/v4/timeseries/asset-metrics"
CSV_URL = "https://raw.githubusercontent.com/coinmetrics/data/master/csv/eth.csv"

METRICS = ["PriceUSD", "AdrActCnt", "TxCnt", "TxTfrCnt", "FeeTotNtv", "IssTotNtv",
           "SplyCur", "SplyExNtv", "FlowInExNtv", "FlowOutExNtv", "BlkCnt"]

API_DS = Dataset("coinmetrics_api", "eth_daily")
CSV_DS = Dataset("coinmetrics_csv", "eth_daily")

REVISION_DAYS = 7  # Coin Metrics révise parfois les derniers jours


def parse_api_page(payload: dict) -> pd.DataFrame:
    rows = payload.get("data", [])
    if not rows:
        return pd.DataFrame(columns=["date", *METRICS])
    df = pd.DataFrame(rows)
    df["date"] = to_utc_day(df.pop("time"))
    # Les métriques « exchanges » ont une colonne « <m>-status » : « flash »
    # (provisoire, révisable) ou « reviewed ». On la garde dans le cache brut
    # pour savoir d'où reprendre ; « -status-time » n'est pas retenu.
    status = [f"{m}-status" for m in METRICS if f"{m}-status" in df.columns]
    df = df[["date", *[m for m in METRICS if m in df.columns], *status]].copy()
    for c in df.columns.drop(["date", *status]):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def resume_from(cached: pd.DataFrame) -> pd.Timestamp:
    """Premier jour à réextraire : le plus ancien jour « flash », ou les 7 derniers jours."""
    if cached.empty:
        return config.START
    start = cached.date.max() - pd.Timedelta(days=REVISION_DAYS)
    status = [c for c in cached.columns if c.endswith("-status")]
    if status:
        flash = cached.loc[(cached[status] == "flash").any(axis=1), "date"]
        if not flash.empty:
            start = min(start, flash.min())
    return start


def parse_csv(text: str) -> pd.DataFrame:
    df = pd.read_csv(io.StringIO(text))
    keep = ["time", *[m for m in METRICS if m in df.columns]]
    df = df[keep].copy()
    df["date"] = to_utc_day(df.pop("time"))
    return df.dropna(subset=[m for m in METRICS if m in df.columns], how="all")


def fetch_api(start: pd.Timestamp | None = None, ds: Dataset = API_DS) -> pd.DataFrame:
    if start is None:
        start = resume_from(ds.read())
    params = {"assets": "eth", "metrics": ",".join(METRICS), "frequency": "1d",
              "start_time": start.strftime("%Y-%m-%d"), "page_size": 10000}
    frames, url = [], API
    while url:
        payload = get_json(url, params=params if url == API else None)
        frames.append(parse_api_page(payload))
        url = payload.get("next_page_url")
    new = pd.concat(frames, ignore_index=True)
    return ds.merge_write(new, origin=f"{API} metrics={','.join(METRICS)}")


def fetch_csv(ds: Dataset = CSV_DS) -> pd.DataFrame:
    import requests

    from ..http import UA
    r = requests.get(CSV_URL, headers={"User-Agent": UA}, timeout=300)
    r.raise_for_status()
    return ds.merge_write(parse_csv(r.text), origin=CSV_URL)


def load() -> tuple[pd.DataFrame, str]:
    """API si disponible, sinon CSV — jamais un mélange jour par jour.

    Vérifié le 2026-12-03 sur 3 951 jours communs : prix, adresses, frais,
    émission et offre sont identiques entre API et CSV, mais les métriques
    « exchanges » (SplyExNtv, FlowIn/OutExNtv) diffèrent tous les jours
    (ex. 2021-01-01 : 33,3 M ETH sur exchanges via l'API contre 18,5 M dans
    le CSV) — attribution d'adresses différente. Mélanger les deux créerait
    une rupture artificielle.
    """
    api, csv = API_DS.read(), CSV_DS.read()
    if api.empty and csv.empty:
        raise FileNotFoundError("aucun cache Coin Metrics : lancer fetch_api() ou fetch_csv()")
    if api.empty:
        return csv, "csv"
    return api[["date", *[m for m in METRICS if m in api.columns]]], "api"

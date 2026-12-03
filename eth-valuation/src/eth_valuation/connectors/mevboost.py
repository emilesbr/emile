"""Relays MEV-Boost (API data publique, spécification « relay data API ») : repli MEV.

Schéma vérifié par appel test le 2026-12-03 sur les six relays listés :
``GET <relay>/relay/v1/data/bidtraces/proposer_payload_delivered?limit=N&cursor=SLOT``
→ ``[{"slot", "block_number", "block_hash", "value" (wei, payé au proposeur), ...}]``,
du plus récent au plus ancien ; ``cursor`` = slot maximal renvoyé.

L'historique complet représente des millions de slots : l'extraction avance
page par page vers le passé, le cache garde le plus ancien slot atteint, et
une relance reprend là (``max_pages`` borne une exécution). Un même bloc peut
être livré par plusieurs relays : dédoublonnage par ``block_hash``.
Source principale du MEV : Dune (clé requise).
"""
from __future__ import annotations

import pandas as pd

from ..cache import Dataset
from ..http import get_json

RELAYS = {
    "flashbots": "https://boost-relay.flashbots.net",
    "ultrasound": "https://relay.ultrasound.money",
    "agnostic": "https://agnostic-relay.net",
    # bloxroute.max-profit.blxrbdn.com : injoignable le 2026-12-03 (hôte hors service)
    "bloxroute_regulated": "https://bloxroute.regulated.blxrbdn.com",
    "aestus": "https://aestus.live",
    "titan": "https://titanrelay.xyz",
}
PATH = "/relay/v1/data/bidtraces/proposer_payload_delivered"
PAGE = 200
PAGE_LIMIT = {"bloxroute_regulated": 100}  # HTTP 400 « maximum limit is 100 » (2026-12-03)
BEACON_GENESIS = 1606824023  # 2020-12-01T12:00:23Z
WEI = 10**18


def slot_to_date(slot: pd.Series) -> pd.Series:
    return pd.to_datetime(BEACON_GENESIS + 12 * slot.astype("int64"), unit="s", utc=True).dt.floor("D")


def parse_page(payload: list, relay: str) -> pd.DataFrame:
    if not payload:
        return pd.DataFrame(columns=["slot", "block_number", "block_hash", "value_wei", "relay"])
    df = pd.DataFrame(payload)[["slot", "block_number", "block_hash", "value"]]
    df = df.rename(columns={"value": "value_wei"})
    df["slot"] = df["slot"].astype("int64")
    df["block_number"] = df["block_number"].astype("int64")
    df["value_wei"] = df["value_wei"].astype(str)  # > 2**63 possible : texte, converti à l'agrégation
    df["relay"] = relay
    return df


def dataset(relay: str) -> Dataset:
    return Dataset("mevboost", relay, keys=("slot", "block_hash"))


def fetch_relay(relay: str, max_pages: int = 50) -> pd.DataFrame:
    ds = dataset(relay)
    cached = ds.read()
    cursor = int(cached.slot.min()) - 1 if not cached.empty else None
    frames = []
    for _ in range(max_pages):
        params = {"limit": PAGE_LIMIT.get(relay, PAGE), **({"cursor": cursor} if cursor is not None else {})}
        page = parse_page(get_json(RELAYS[relay] + PATH, params=params), relay)
        if page.empty:
            break
        frames.append(page)
        cursor = int(page.slot.min()) - 1
    if not frames:
        return cached
    return ds.merge_write(pd.concat(frames, ignore_index=True), origin=RELAYS[relay] + PATH)


def fetch_recent(relay: str, max_pages: int = 500) -> pd.DataFrame:
    """Complète vers le présent : pagine depuis le slot le plus récent jusqu'au cache."""
    ds = dataset(relay)
    cached = ds.read()
    if cached.empty:
        return fetch_relay(relay, max_pages=max_pages)
    newest = int(cached.slot.max())
    frames, cursor = [], None
    for _ in range(max_pages):
        params = {"limit": PAGE_LIMIT.get(relay, PAGE), **({"cursor": cursor} if cursor is not None else {})}
        page = parse_page(get_json(RELAYS[relay] + PATH, params=params), relay)
        if page.empty:
            break
        frames.append(page[page.slot > newest])
        if int(page.slot.min()) <= newest:
            break
        cursor = int(page.slot.min()) - 1
    if not frames:
        return cached
    return ds.merge_write(pd.concat(frames, ignore_index=True), origin=RELAYS[relay] + PATH)


MERGE_SLOT = 4700013  # premier slot post-Merge : aucun paiement MEV-Boost avant


def backfill(relay: str, chunk_pages: int = 100) -> int:
    """Remonte l'historique d'un relay jusqu'au Merge, en sauvegardant tous les ``chunk_pages``.

    Reprenable : relancer repart du plus ancien slot en cache. Renvoie le nombre de lignes.
    """
    while True:
        before = dataset(relay).read()
        n0 = len(before)
        after = fetch_relay(relay, max_pages=chunk_pages)
        oldest = int(after.slot.min()) if not after.empty else None
        print(f"[{relay}] {len(after)} lignes, plus ancien slot {oldest}", flush=True)
        if len(after) == n0 or (oldest is not None and oldest <= MERGE_SLOT):
            return len(after)


def daily_mev(frames: list[pd.DataFrame]) -> pd.DataFrame:
    df = pd.concat(frames, ignore_index=True).drop_duplicates("block_hash")
    df["mev_eth"] = df.value_wei.map(int) / WEI
    df["date"] = slot_to_date(df.slot)
    return df.groupby("date", as_index=False).agg(mev_relay_eth=("mev_eth", "sum"),
                                                  mev_relay_blocks=("slot", "size"))

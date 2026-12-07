"""Chemins, dates protocolaires et lecture des variables d'environnement.

Aucune valeur secrète n'est lue ici au-delà de sa *présence* : les connecteurs
qui en ont besoin la lisent eux-mêmes au moment de l'appel, et ne l'affichent
jamais.
"""
from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

# Chemins résolus en absolu à l'import : indépendants du cwd de l'appelant.
ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"
OUTPUTS = ROOT / "outputs"

START = pd.Timestamp("2015-07-30", tz="UTC")  # bloc genèse

# Mises à jour protocolaires (UTC, jour d'activation sur le mainnet)
EIP1559 = pd.Timestamp("2021-08-05", tz="UTC")
MERGE = pd.Timestamp("2022-09-15", tz="UTC")
DENCUN = pd.Timestamp("2024-03-13", tz="UTC")
EVENTS = {"EIP-1559": EIP1559, "Merge": MERGE, "Dencun": DENCUN}

DEPOSIT_CONTRACT = "0x00000000219ab540356cBB839Cbe05303d7705Fa"

ENV_VARS = {
    "DUNE_API_KEY": "Dune (MEV ; repli burn/tips, staking, volume)",
    "GOOGLE_APPLICATION_CREDENTIALS": "BigQuery (burn, tips, blobs)",
    "GCP_PROJECT_ID": "BigQuery (projet de facturation)",
    "BEACONCHAIN_API_KEY": "beaconcha.in (staking)",
    "ETH_BEACON_URL": "nœud consensus (staking)",
    "ETH_RPC_URL": "nœud d'exécution (repli burn/tips)",
}


def has_env(name: str) -> bool:
    """Indique si la variable est définie et non vide, sans exposer sa valeur."""
    return bool(os.environ.get(name, "").strip())


class MissingCredential(RuntimeError):
    """Une source exige une clé absente : on s'arrête sur cette source seulement."""

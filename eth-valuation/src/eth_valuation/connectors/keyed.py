"""Sources qui exigent une clé ou un accès non fourni à ce stade.

Règle du projet : on ne devine pas les endpoints. Tant que la clé n'est pas
disponible et que le schéma n'a pas été vérifié par un appel réel, ces
connecteurs s'arrêtent explicitement (``MissingCredential``) au lieu de
produire des données approchées. Le pipeline les saute et les signale dans
``data/QUALITY.md``.
"""
from __future__ import annotations

from .. import config

# source -> (variables d'environnement acceptées (une suffit), variables produites)
KEYED_SOURCES = {
    "bigquery": (("GOOGLE_APPLICATION_CREDENTIALS",),
                 "burn, tips, blobs (nombre, blob gas, frais)"),
    "dune": (("DUNE_API_KEY",),
             "MEV ; repli burn/tips, blobs, staking (dépôts), volume économique"),
    "beacon": (("BEACONCHAIN_API_KEY", "ETH_BEACON_URL"),
               "ETH staké, validateurs actifs, files d'entrée/sortie, rendement"),
    "rpc": (("ETH_RPC_URL",), "repli burn/tips via eth_feeHistory"),
}


def status() -> dict[str, dict]:
    out = {}
    for name, (envs, provides) in KEYED_SOURCES.items():
        present = [e for e in envs if config.has_env(e)]
        out[name] = {"env": envs, "provides": provides, "available": bool(present)}
    return out


def require(name: str) -> None:
    envs, provides = KEYED_SOURCES[name]
    if not any(config.has_env(e) for e in envs):
        raise config.MissingCredential(
            f"source « {name} » ({provides}) : variable manquante, une parmi {', '.join(envs)}")
    raise NotImplementedError(
        f"source « {name} » : clé présente, mais le connecteur attend la vérification du schéma "
        "par un appel réel avant d'être écrit")

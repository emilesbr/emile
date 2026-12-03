"""Contrôles de cohérence obligatoires.

Chaque contrôle renvoie un ``Check`` : ``ok``, ``echec`` ou ``non_verifiable``
(donnée absente). Un contrôle non vérifiable n'est jamais compté comme réussi.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .. import config

# Avant EIP-1559, l'identité Δoffre = émission est vérifiée à quelques ETH
# près dans Coin Metrics (résidu médian 0, 1er centile −12,7 ETH/j sur
# 2016-01 → 2021-08). Tolérance absolue retenue :
SUPPLY_TOL_ETH = 50.0
# Après EIP-1559, burn et offre viennent de sources différentes : tolérance
# relative sur l'émission du jour en plus de l'absolue.
SUPPLY_TOL_REL = 0.02
# Part minimale des jours qui doivent respecter la tolérance
SUPPLY_MIN_SHARE = 0.99


@dataclass
class Check:
    name: str
    status: str  # ok | echec | non_verifiable
    detail: str


def _available(df: pd.DataFrame, col: str) -> bool:
    return col in df and df[col].notna().any()


def supply_identity(df: pd.DataFrame) -> Check:
    name = "Offre(t) − Offre(t−1) ≈ émission − burn"
    d = df.set_index("date") if "date" in df else df
    delta = d.supply_eth.diff()
    pre = (d.index < config.EIP1559)
    res_pre = (delta - d.issuance_eth)[pre].dropna()
    tol_pre = SUPPLY_TOL_ETH
    share_pre = (res_pre.abs() <= tol_pre).mean() if len(res_pre) else float("nan")
    msg = [f"avant EIP-1559 (burn = 0) : {share_pre:.2%} des {len(res_pre)} jours à ±{tol_pre:.0f} ETH"]
    ok_pre = share_pre >= SUPPLY_MIN_SHARE

    if not _available(d, "burn_eth"):
        msg.append("après EIP-1559 : burn indisponible (source à clé manquante)")
        return Check(name, "echec" if not ok_pre else "non_verifiable", " ; ".join(msg))

    post = ~pre
    if "burn_measured" in d:  # le burn implicite vérifierait l'identité par construction
        post &= d.burn_measured == 1
    res_post = (delta - (d.issuance_eth - d.burn_eth))[post].dropna()
    tol_post = SUPPLY_TOL_ETH + SUPPLY_TOL_REL * d.issuance_eth.reindex(res_post.index).abs()
    share_post = (res_post.abs() <= tol_post).mean() if len(res_post) else float("nan")
    msg.append(f"après EIP-1559, jours à burn mesuré : {share_post:.2%} des {len(res_post)} jours dans la tolérance "
               f"(±{SUPPLY_TOL_ETH:.0f} ETH + {SUPPLY_TOL_REL:.0%} de l'émission)")
    if len(res_post):  # diagnostics : un écart isolé ou un biais qui s'accumule ?
        worst = res_post.abs().sort_values(ascending=False).head(3)
        burn_cum = d.burn_eth.reindex(res_post.index).sum()
        msg.append(f"résidu médian {res_post.median():+.1f} ETH/jour, cumulé {res_post.sum():+,.0f} ETH "
                   f"({res_post.sum() / burn_cum:+.2%} du burn cumulé) ; pires jours : "
                   + ", ".join(f"{i.date()} ({res_post[i]:+,.0f})" for i in worst.index))
    ok = ok_pre and share_post >= SUPPLY_MIN_SHARE
    return Check(name, "ok" if ok else "echec", " ; ".join(msg))


def zero_before(df: pd.DataFrame, col: str, when: pd.Timestamp, label: str) -> Check:
    name = f"{col} nul avant {label} ({when.date()})"
    d = df.set_index("date") if "date" in df else df
    if not _available(d, col):
        return Check(name, "non_verifiable", f"{col} indisponible (source à clé manquante)")
    before = d.loc[d.index < when, col].dropna()
    bad = before[before != 0]
    if bad.empty:
        return Check(name, "ok", f"{len(before)} jours, tous nuls")
    return Check(name, "echec", f"{len(bad)} jours non nuls, ex. {bad.index[0].date()} = {bad.iloc[0]:g}")


def run_all(df: pd.DataFrame) -> list[Check]:
    return [
        supply_identity(df),
        zero_before(df, "burn_eth", config.EIP1559, "EIP-1559"),
        zero_before(df, "blob_count", config.DENCUN, "Dencun"),
        zero_before(df, "blob_fees_eth", config.DENCUN, "Dencun"),
    ]

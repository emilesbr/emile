"""Rapport ``data/QUALITY.md`` : couverture, valeurs manquantes, aberrations, contrôles."""
from __future__ import annotations

import json

import pandas as pd

from .. import config
from ..connectors import keyed
from . import checks
from .build_daily import SOURCES

SPIKE_K = 4.0  # même règle que la v1 : > 4× la médiane mobile centrée 90 j


def spikes(s: pd.Series, k: float = SPIKE_K) -> pd.Series:
    s = s.dropna()
    if s.empty or (s <= 0).all():
        return s.iloc[:0]
    med = s.rolling(90, min_periods=30, center=True).median()
    return s[(s > k * med) & (med > 0)]


def coverage_table(df: pd.DataFrame) -> pd.DataFrame:
    d = df.set_index("date")
    rows = []
    for c in d.columns:
        s = d[c]
        nn = s.dropna()
        if nn.empty:
            rows.append({"variable": c, "source": SOURCES.get(c, "?"), "début": "—", "fin": "—",
                         "manquants (dans la couverture)": "100 %", "aberrations": "—"})
            continue
        span = s.loc[nn.index.min():nn.index.max()]
        sp = spikes(s)
        ex = ", ".join(str(x.date()) for x in sp.index[:3]) + (" …" if len(sp) > 3 else "")
        rows.append({
            "variable": c, "source": SOURCES.get(c, "?"),
            "début": str(nn.index.min().date()), "fin": str(nn.index.max().date()),
            "manquants (dans la couverture)": f"{span.isna().mean():.1%}",
            "aberrations": f"{len(sp)}" + (f" ({ex})" if len(sp) else ""),
        })
    return pd.DataFrame(rows)


def _md_table(t: pd.DataFrame) -> str:
    head = "| " + " | ".join(t.columns) + " |"
    sep = "|" + "|".join("---" for _ in t.columns) + "|"
    body = ["| " + " | ".join(str(v) for v in r) + " |" for r in t.itertuples(index=False)]
    return "\n".join([head, sep, *body])


def _raw_meta() -> list[str]:
    out = []
    for p in sorted(config.RAW.glob("*/*.meta.json")):
        m = json.loads(p.read_text())
        out.append(f"- `{m['source']}/{m['dataset']}` : extrait le {m['extracted_at'][:19]}Z, "
                   f"{m['rows']} lignes, {m.get('first_date', '?')} → {m.get('last_date', '?')}")
    return out


def write_report(df: pd.DataFrame) -> str:
    res = checks.run_all(df)
    ks = keyed.status()
    lines = [
        "# Qualité des données — `eth_daily.parquet`",
        "",
        f"Généré le {pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M} UTC. "
        f"{len(df)} jours, du {df.date.min().date()} au {df.date.max().date()} (UTC).",
        "",
        "## Contrôles de cohérence",
        "",
        *[f"- **{c.status.upper()}** — {c.name} : {c.detail}" for c in res],
        "",
        "## Sources à clé",
        "",
        *[f"- `{n}` : {'disponible' if s['available'] else 'MANQUANTE'} "
          f"({' ou '.join(s['env'])}) → {s['provides']}" for n, s in ks.items()],
        "",
        "## Couverture par variable",
        "",
        f"Aberrations : jours > {SPIKE_K:g}× la médiane mobile centrée sur 90 jours "
        "(règle de la v1), signalés et non corrigés dans les colonnes brutes.",
        "",
        _md_table(coverage_table(df)),
        "",
        "## Remarques",
        "",
        "- **Exchanges (Coin Metrics)** : l'API Community et le CSV GitHub donnent des valeurs "
        "différentes tous les jours pour `SplyExNtv`, `FlowInExNtv`, `FlowOutExNtv` (attribution "
        "d'adresses révisée ; ex. 2021-01-01 : 33,3 M ETH via l'API contre 18,5 M ETH dans le CSV "
        "utilisé par la v1). La v2 utilise l'API seule ; le CSV n'est qu'un repli complet, "
        "jamais mélangé jour par jour. Prix, adresses, frais, émission et offre sont identiques "
        "entre les deux sur 3 951 jours communs. En accès Community, ces métriques exchanges "
        "sont toutes marquées `flash` (provisoires) par Coin Metrics, y compris en 2015 : "
        "elles peuvent encore être révisées.",
        "- **`burn_implied_eth`** = émission − Δoffre (Coin Metrics). C'est un diagnostic, pas la "
        "variable burn : il sert de recoupement quand la vraie source (BigQuery/Dune/RPC) est là.",
        "- **Burn** : `burn_eth` = burn du base fee + frais de blobs, mesuré par le RPC public "
        "(blocs ≥ 15 500 000, historique antérieur élagué sur ce nœud). Entre EIP-1559 et le "
        "premier jour RPC complet, c'est le burn mesuré par BigQuery s'il a été extrait, sinon le burn implicite de l'offre (`burn_measured` = 0) ; "
        "l'identité d'offre n'est contrôlée que sur les jours mesurés (elle serait vraie par "
        "construction ailleurs). Avant EIP-1559, `burn_eth` = 0 par définition : le contrôle "
        "« burn nul avant EIP-1559 » est donc trivial ici.",
        "- **Écart d'identité à expliquer** : sur les premiers jours mesurés (sept. 2022), "
        "Δoffre − (émission − burn) vaut environ +45 ETH/jour de façon systématique (burn mesuré > "
        "burn implicite Coin Metrics), avant comme après le Merge ; dans la tolérance, mais pas "
        "encore expliqué. Le jour du Merge (2022-09-15) est incohérent dans Coin Metrics lui-même "
        "(burn implicite négatif) et sort de la tolérance.",
        "- **Prix du blob gas** : recalculé depuis `excessBlobGas` avec le calendrier des forks "
        "de go-ethereum (Cancun, Prague/Osaka, BPO1, BPO2) ; identique à `eth_feeHistory` sur "
        "1 024 blocs récents vérifiés (le nœud refuse `eth_feeHistory` sur les blocs anciens).",
        "- **`active_addresses_clean`** applique le filtre de la v1 (attaque DoS de fin 2016).",
        "- **TVL** : DefiLlama la donne en USD, convertie ici en ETH-équivalent par le prix du "
        "jour ; growthepie fournit directement `tvl_eth`. Les deux mêlent tous les actifs, pas "
        "seulement l'ETH bloqué : l'offre liquide qui en découle est un minorant.",
        "- **MEV par les relays** (repli) : profondeur d'historique constatée le 2026-12-03 — "
        "Flashbots jusqu'au Merge ; Ultrasound jusqu'au slot 8 M au moins ; Titan et bloXroute "
        "(regulated) jusqu'au slot 12 M au moins ; Aestus et Agnostic quelques jours seulement ; "
        "relays disparus absents. `mev_relay_eth` est donc un minorant, et "
        "`mev_relay_block_share` mesure la part des blocs couverts chaque jour.",
        "- **L2 (growthepie)** : somme des chaînes suivies hors `ethereum` ; la liste évolue "
        "(`l2_chains_reporting`), et `l2_daa` peut compter deux fois une adresse active sur "
        "plusieurs L2.",
        "",
        "## Extractions en cache",
        "",
        *_raw_meta(),
        "",
    ]
    text = "\n".join(lines)
    (config.DATA / "QUALITY.md").write_text(text, encoding="utf-8")
    return text

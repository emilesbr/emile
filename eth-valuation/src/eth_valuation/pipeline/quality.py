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


def _keyed_lines(ks: dict) -> list[str]:
    out = []
    for n, s in ks.items():
        state = ("disponible" if s["available"] else
                 f"extraction locale versionnée (`{s['external_file'].relative_to(config.ROOT)}`)"
                 if s["external_file"] else "MANQUANTE")
        out.append(f"- `{n}` : {state} ({' ou '.join(s['env'])}) → {s['provides']}")
        if n == "bigquery":
            out += _bigquery_coverage()
    return out


def _relay_depth() -> str:
    import pyarrow.parquet as pq
    from ..connectors import mevboost
    parts = []
    for r in mevboost.RELAYS:
        p = mevboost.dataset(r).path
        if p.exists():
            slots = pq.read_table(p, columns=["slot"]).column("slot").to_pandas().astype("int64")
            first = mevboost.slot_to_date(pd.Series([slots.min()])).iloc[0].date()
            parts.append(f"{r} depuis le {first}")
    return "; ".join(parts) or "aucun cache"


def _bigquery_coverage() -> list[str]:
    f = keyed.EXTERNAL_FILES["bigquery"]
    if not f.exists():
        return []
    b = pd.read_parquet(f).set_index("date")
    out = []
    for c in b.columns:
        s = b[c].dropna()
        if len(s):
            out.append(f"  - `{c}` : {s.index.min().date()} → {s.index.max().date()} ({len(s)} jours)")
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
        *_keyed_lines(ks),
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
        "- **Identité d'offre (échec assumé, non maquillé)** : le seuil de 99 % des jours n'est "
        "pas atteint après EIP-1559. Les écarts sont des jours isolés (±100 à ±500 ETH, plus "
        "2022-09-15, jour du Merge, incohérent dans Coin Metrics lui-même, et 2024-07-02 à "
        "−6 128 ETH), pas une dérive : le résidu cumulé reste de l'ordre de 0,3 % du burn cumulé "
        "(détail dans le contrôle ci-dessus). Avant le Merge, le résidu est d'environ +45 à "
        "+50 ETH/jour de façon systématique (burn mesuré > burn implicite Coin Metrics), pas "
        "encore expliqué. Le burn lui-même n'est pas en cause : BigQuery et le RPC concordent "
        "à 1e-12 ETH près sur tous les jours communs ; l'écart vient de l'offre ou de "
        "l'émission Coin Metrics.",
        "- **BigQuery** : extraction locale (`scripts/bigquery_extract.py`), agrégats "
        "journaliers. Retraits de staking et gas identiques au RPC sur les jours communs. "
        "Les dépôts de staking sont extraits par tranches (la table `logs` coûte ~300 Go de "
        "quota par an d'historique) : couverture partielle indiquée ci-dessus. "
        "`econ_volume_adj_eth` = transferts natifs réussis hors auto-envois ; il culmine en "
        "2017 (jusqu'à 46 M ETH/jour, mouvements internes de plateformes probables) : à "
        "filtrer dans le modèle.",
        "- **Prix du blob gas** : recalculé depuis `excessBlobGas` avec le calendrier des forks "
        "de go-ethereum (Cancun, Prague/Osaka, BPO1, BPO2) ; identique à `eth_feeHistory` sur "
        "1 024 blocs récents vérifiés (le nœud refuse `eth_feeHistory` sur les blocs anciens).",
        "- **`active_addresses_clean`** applique le filtre de la v1 (attaque DoS de fin 2016).",
        "- **TVL** : DefiLlama la donne en USD, convertie ici en ETH-équivalent par le prix du "
        "jour ; growthepie fournit directement `tvl_eth`. Les deux mêlent tous les actifs, pas "
        "seulement l'ETH bloqué : l'offre liquide qui en découle est un minorant.",
        "- **MEV par les relays** (repli) : chaque relay ne sert qu'une partie de son historique "
        "(profondeur en cache : " + _relay_depth() + ") ; les relays disparus sont absents. "
        "`mev_relay_eth` est donc un minorant, et `mev_relay_block_share` mesure la part des "
        "blocs couverts chaque jour.",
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

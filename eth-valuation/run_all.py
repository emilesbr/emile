"""Rafraîchit les données, réestime le modèle et régénère le rapport.

Usage : python run_all.py [--offline]
  --offline : n'interroge aucune API, reconstruit à partir du cache local.

Étape 1 (données) seulement à ce stade ; les étapes modèle / validation /
rapport s'ajouteront ici.
"""
from __future__ import annotations

import argparse
import sys
import traceback

from eth_valuation import config
from eth_valuation.connectors import coinmetrics, defillama, growthepie, keyed, mevboost, rpc
from eth_valuation.pipeline import build_daily, quality

KEYLESS = [
    ("coinmetrics_api", coinmetrics.fetch_api),
    ("coinmetrics_csv (repli)", coinmetrics.fetch_csv),
    ("defillama_tvl", defillama.fetch_tvl),
    ("defillama_stablecoins", defillama.fetch_stablecoins),
    ("growthepie", growthepie.fetch),
]


def refresh(relay_pages: int) -> dict[str, str]:
    report = {}
    for name, fn in KEYLESS:
        try:
            fn()
            report[name] = "ok"
        except Exception as e:  # une source en échec n'arrête pas les autres
            report[name] = f"ÉCHEC : {e}"
            traceback.print_exc(limit=1)
    try:  # paquets de blocs complets manquants (reprise ; le premier remplissage se lance à part)
        rpc.backfill()
        report["rpc"] = "ok"
    except Exception as e:
        report["rpc"] = f"ÉCHEC : {e}"
    if relay_pages:
        for r in mevboost.RELAYS:
            try:
                mevboost.fetch_recent(r)                        # vers le présent
                mevboost.fetch_relay(r, max_pages=relay_pages)  # vers le passé
                report[f"relay_{r}"] = "ok (partiel)"
            except Exception as e:
                report[f"relay_{r}"] = f"ÉCHEC : {e}"
    for name in keyed.KEYED_SOURCES:
        try:
            keyed.require(name)
        except config.MissingCredential as e:
            report[name] = f"ARRÊT : {e}"
        except NotImplementedError as e:
            report[name] = f"EN ATTENTE : {e}"
    return report


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--offline", action="store_true")
    p.add_argument("--relay-pages", type=int, default=0,
                   help="pages de 200 slots à remonter par relay MEV-Boost (repli MEV, 0 = aucune)")
    a = p.parse_args(argv)
    if not a.offline:
        for k, v in refresh(a.relay_pages).items():
            print(f"[données] {k:28s} {v}")
    df = build_daily.write()
    quality.write_report(df)
    print(f"[données] eth_daily.parquet : {len(df)} jours × {df.shape[1] - 1} variables "
          f"({df.date.min().date()} → {df.date.max().date()}) ; rapport : data/QUALITY.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())

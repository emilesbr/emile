"""Extraction BigQuery à lancer EN LOCAL (sandbox gratuit) — agrégats journaliers seulement.

Produit ``data/external/bigquery_daily.parquet`` (+ ``.meta.json``) : aucune donnée
personnelle ni secrète, seulement des sommes par jour UTC. Ce fichier est ensuite
poussé dans le dépôt et lu par le pipeline (le conteneur cloud n'a pas d'accès GCP).

Prérequis (voir README) : ``gcloud auth application-default login`` et un projet GCP
(le sandbox BigQuery suffit, sans facturation).

    python scripts/bigquery_extract.py --project MON_PROJET            # estime, demande confirmation
    python scripts/bigquery_extract.py --project MON_PROJET --only blocks

Chaque requête est d'abord simulée (``dry_run``, gratuit) : le volume lu est affiché
et le script s'arrête si le total dépasse ``--budget-gb`` (900 Go par défaut, sous le
quota gratuit mensuel de 1 To du sandbox).

Schémas vérifiés le 2026-12-03 dans blockchain-etl/ethereum-etl-airflow
(dags/resources/stages/enrich/schemas) ; événement de dépôt vérifié sur des journaux
réels : topic0 = keccak("DepositEvent(bytes,bytes,bytes,bytes,bytes)"), montant =
8 octets little-endian en gwei au caractère hexadécimal 704 de ``data`` (après « 0x »).
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "external" / "bigquery_daily.parquet"

DEPOSIT_CONTRACT = "0x00000000219ab540356cbb839cbe05303d7705fa"  # minuscules : format blockchain-etl
DEPOSIT_TOPIC = "0x649bbc62d0e31342afea4e5cd82d4049e7e1ee912fc0889aa790803be39038c5"
AMOUNT_HEX_POS = 704  # position (0-indexée) après « 0x » ; SUBSTR est 1-indexé et « 0x » fait 2

DEFAULT_START = {"blocks": "2021-07-01", "deposits": "2020-10-14", "volume": "2015-07-30"}

QUERIES = {
    # Burn du base fee, gas, blob gas, retraits de staking (gwei → ETH)
    "blocks": """
SELECT
  DATE(timestamp) AS date,
  COUNT(*) AS bq_blocks,
  SUM(CAST(gas_used AS BIGNUMERIC) * CAST(IFNULL(base_fee_per_gas, 0) AS BIGNUMERIC))
      / 1000000000000000000 AS bq_burn_base_eth,
  SUM(gas_used) AS bq_gas_used,
  SUM(IFNULL(blob_gas_used, 0)) AS bq_blob_gas_used,
  SUM((SELECT IFNULL(SUM(CAST(w.amount AS BIGNUMERIC)), 0) FROM UNNEST(withdrawals) AS w))
      / 1000000000 AS bq_withdrawals_eth,
  SUM(ARRAY_LENGTH(withdrawals)) AS bq_withdrawals_n
FROM `bigquery-public-data.crypto_ethereum.blocks`
WHERE timestamp >= TIMESTAMP(@start_date) AND timestamp < TIMESTAMP(@end_date)
GROUP BY date
""",
    # Dépôts au contrat de dépôt (y compris via des contrats, ex. Lido : l'événement est émis)
    "deposits": f"""
SELECT
  DATE(block_timestamp) AS date,
  COUNT(*) AS bq_deposits_n,
  SUM(CAST(CONCAT('0x', TO_HEX(REVERSE(FROM_HEX(SUBSTR(data, {AMOUNT_HEX_POS + 3}, 16))))) AS INT64))
      / 1000000000 AS bq_deposits_eth
FROM `bigquery-public-data.crypto_ethereum.logs`
WHERE block_timestamp >= TIMESTAMP(@start_date) AND block_timestamp < TIMESTAMP(@end_date)
  AND address = '{DEPOSIT_CONTRACT}'
  AND topics[SAFE_OFFSET(0)] = '{DEPOSIT_TOPIC}'
GROUP BY date
""",
    # Volume économique (transferts natifs réussis, hors auto-envois) — ETH
    "volume": """
SELECT
  DATE(block_timestamp) AS date,
  COUNT(*) AS bq_native_transfers_n,
  SUM(value) / 1000000000000000000 AS bq_native_transfer_eth
FROM `bigquery-public-data.crypto_ethereum.transactions`
WHERE block_timestamp >= TIMESTAMP(@start_date) AND block_timestamp < TIMESTAMP(@end_date)
  AND value > 0
  AND IFNULL(receipt_status, 1) = 1
  AND from_address != IFNULL(to_address, '')
GROUP BY date
""",
}

# Plages plausibles (contrôle à la sortie : une erreur de parsing se voit ici)
SANITY = {
    "bq_burn_base_eth": (0, 200_000),
    "bq_withdrawals_eth": (0, 2_000_000),
    "bq_deposits_eth": (0, 3_000_000),
    "bq_native_transfer_eth": (0, 100_000_000),
}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--project", required=True, help="identifiant du projet GCP (facturation / sandbox)")
    p.add_argument("--only", choices=list(QUERIES), action="append", help="ne lancer que ces requêtes")
    p.add_argument("--budget-gb", type=float, default=900.0)
    p.add_argument("--start-date", default=None,
                   help="jour inclus (par défaut, le début naturel de chaque requête : "
                        "utile pour découper 'deposits' en tranches mensuelles)")
    p.add_argument("--end-date", default=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                   help="jour exclu (par défaut aujourd'hui UTC : jours complets seulement)")
    p.add_argument("--yes", action="store_true", help="ne pas demander de confirmation")
    a = p.parse_args(argv)

    from google.cloud import bigquery
    import pandas as pd

    client = bigquery.Client(project=a.project)
    names = a.only or list(QUERIES)

    def params_for(n):
        start = a.start_date or DEFAULT_START[n]
        return [bigquery.ScalarQueryParameter("start_date", "STRING", start),
                bigquery.ScalarQueryParameter("end_date", "STRING", a.end_date)]

    est = {}
    for n in names:
        job = client.query(QUERIES[n], job_config=bigquery.QueryJobConfig(
            dry_run=True, use_query_cache=False, query_parameters=params_for(n)))
        est[n] = job.total_bytes_processed / 1e9
        print(f"[estimation] {n:9s} {est[n]:8.1f} Go lus")
    total = sum(est.values())
    print(f"[estimation] total     {total:8.1f} Go (budget {a.budget_gb:.0f} Go)")
    if total > a.budget_gb:
        print("ARRÊT : au-delà du budget. Lancer les requêtes séparément (--only), "
              "et pour 'deposits' découper par tranches de dates (--start-date/--end-date) "
              "étalées sur plusieurs mois (quota gratuit ~1 To/mois).")
        return 2
    if not a.yes and input("Lancer ? [o/N] ").strip().lower() not in ("o", "oui", "y", "yes"):
        return 1

    frames, billed = [], {}
    for n in names:
        job = client.query(QUERIES[n], job_config=bigquery.QueryJobConfig(query_parameters=params_for(n)))
        df = job.result().to_dataframe()
        billed[n] = (job.total_bytes_billed or 0) / 1e9
        df["date"] = pd.to_datetime(df["date"], utc=True)
        for c in df.columns.drop("date"):
            df[c] = pd.to_numeric(df[c].astype(str), errors="coerce").astype("float64")
        frames.append(df.set_index("date"))
        print(f"[ok] {n}: {len(df)} jours, {billed[n]:.1f} Go facturés")

    out = pd.concat(frames, axis=1).sort_index()
    if OUT.exists():  # fusion avec une extraction précédente (--only) : les nouvelles colonnes priment
        prev = pd.read_parquet(OUT).set_index("date")
        out = out.combine_first(prev)
    bad = []
    for c, (lo, hi) in SANITY.items():
        if c in out and not out[c].dropna().between(lo, hi).all():
            bad.append(f"{c} hors [{lo}, {hi}] : min {out[c].min()}, max {out[c].max()}")
    if bad:
        print("ARRÊT : valeurs implausibles, rien n'est écrit :\n  " + "\n  ".join(bad))
        return 3

    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.reset_index().to_parquet(OUT, index=False)
    meta = {"extracted_at": datetime.now(timezone.utc).isoformat(), "end_date_excluded": a.end_date,
            "queries": {n: QUERIES[n].strip() for n in names}, "gb_billed": billed,
            "rows": int(len(out)), "columns": list(out.columns)}
    OUT.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False))
    print(f"[écrit] {OUT.relative_to(ROOT)} : {len(out)} jours × {out.shape[1]} colonnes")
    return 0


if __name__ == "__main__":
    sys.exit(main())

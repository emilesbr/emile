# eth-valuation — modèle de valorisation ETH (v2)

Projet indépendant du reste du dépôt (son environnement virtuel, ses tests).

```bash
cd eth-valuation
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'
cp .env.example .env          # puis renseigner les clés disponibles (jamais commité)
.venv/bin/python run_all.py   # rafraîchit les données → data/processed/eth_daily.parquet + data/QUALITY.md
.venv/bin/python -m pytest
```

- `v1/` : script v1 et ses résultats de référence (reproduits à l'identique le 2026-12-03).
- `src/eth_valuation/connectors/` : une source par module ; le schéma de chaque API
  est vérifié par appel réel avant d'écrire le connecteur (date dans la docstring).
- `data/raw/<source>/` : cache Parquet + `.meta.json` (date d'extraction), non versionné.
- `data/QUALITY.md` : couverture, manquants, aberrations, contrôles de cohérence,
  sources à clé manquantes.

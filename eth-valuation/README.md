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

## Extraction BigQuery (à lancer en local, gratuit)

Le conteneur cloud n'a pas d'accès Google Cloud : ce script tourne sur ta machine et
produit un fichier d'agrégats journaliers (aucune donnée sensible), qu'on pousse ensuite.
Il apporte : dépôts et retraits de staking, volume économique (transferts natifs), burn
exact avant septembre 2022.

1. **Projet Google Cloud** : sur https://console.cloud.google.com, créer un projet
   (le « sandbox » BigQuery suffit : pas de carte bancaire, ~1 To de requêtes/mois).
   Noter son identifiant (ex. `eth-valo-123456`). Activer l'API BigQuery si demandé.
2. **Outil gcloud** : installer le Google Cloud CLI (https://cloud.google.com/sdk/docs/install), puis
   ```bash
   gcloud auth application-default login     # ouvre le navigateur, compte Google
   ```
   Les identifiants restent sur ta machine (dossier de configuration gcloud) : ne pas les
   copier dans le dépôt ni dans le chat.
3. **Récupérer le projet et l'environnement** :
   ```bash
   git clone https://github.com/emilesbr/emile.git && cd emile
   git checkout claude/eth-valuation-v2-3cqcjz
   cd eth-valuation
   python3 -m venv .venv
   .venv/bin/pip install -e '.[bigquery]'        # Windows : .venv\Scripts\pip ...
   ```
4. **Lancer** (le script estime d'abord le volume lu, gratuitement, puis demande confirmation) :
   ```bash
   .venv/bin/python scripts/bigquery_extract.py --project TON_ID_DE_PROJET
   ```
   Si l'estimation dépasse le budget (900 Go), lancer les requêtes une par une, à des
   mois différents : `--only blocks`, `--only deposits`, `--only volume`.
5. **Pousser le résultat** :
   ```bash
   git add data/external/bigquery_daily.parquet data/external/bigquery_daily.meta.json
   git commit -m "Extraction BigQuery (agrégats journaliers)"
   git push origin claude/eth-valuation-v2-3cqcjz
   ```

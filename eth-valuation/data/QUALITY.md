# Qualité des données — `eth_daily.parquet`

Généré le 2026-12-03 12:30 UTC. 4144 jours, du 2015-07-30 au 2026-12-02 (UTC).

## Contrôles de cohérence

- **NON_VERIFIABLE** — Offre(t) − Offre(t−1) ≈ émission − burn : avant EIP-1559 (burn = 0) : 99.91% des 2197 jours à ±50 ETH ; après EIP-1559 : burn indisponible (source à clé manquante)
- **NON_VERIFIABLE** — burn_eth nul avant EIP-1559 (2021-08-05) : burn_eth indisponible (source à clé manquante)
- **NON_VERIFIABLE** — blob_count nul avant Dencun (2024-03-13) : blob_count indisponible (source à clé manquante)
- **NON_VERIFIABLE** — blob_fees_eth nul avant Dencun (2024-03-13) : blob_fees_eth indisponible (source à clé manquante)

## Sources à clé

- `bigquery` : MANQUANTE (GOOGLE_APPLICATION_CREDENTIALS) → burn, tips, blobs (nombre, blob gas, frais)
- `dune` : MANQUANTE (DUNE_API_KEY) → MEV ; repli burn/tips, blobs, staking (dépôts), volume économique
- `beacon` : MANQUANTE (BEACONCHAIN_API_KEY ou ETH_BEACON_URL) → ETH staké, validateurs actifs, files d'entrée/sortie, rendement
- `rpc` : MANQUANTE (ETH_RPC_URL) → repli burn/tips via eth_feeHistory

## Couverture par variable

Aberrations : jours > 4× la médiane mobile centrée sur 90 jours (règle de la v1), signalés et non corrigés dans les colonnes brutes.

| variable | source | début | fin | manquants (dans la couverture) | aberrations |
|---|---|---|---|---|---|
| price_usd | coinmetrics_api | 2015-08-08 | 2026-12-02 | 0.0% | 0 |
| active_addresses | coinmetrics_api | 2015-07-30 | 2026-12-02 | 0.0% | 18 (2015-07-30, 2016-10-11, 2016-10-12 …) |
| tx_count | coinmetrics_api | 2015-07-30 | 2026-12-02 | 0.0% | 0 |
| transfer_count | coinmetrics_api | 2015-07-30 | 2026-12-02 | 0.0% | 0 |
| fees_total_eth | coinmetrics_api | 2015-07-30 | 2026-12-02 | 0.0% | 52 (2015-08-07, 2015-08-08, 2015-08-22 …) |
| issuance_eth | coinmetrics_api | 2015-07-30 | 2026-12-02 | 0.0% | 0 |
| supply_eth | coinmetrics_api | 2015-07-30 | 2026-12-02 | 0.0% | 0 |
| supply_exchanges_eth | coinmetrics_api | 2015-07-30 | 2026-12-02 | 0.0% | 0 |
| flow_in_ex_eth | coinmetrics_api | 2015-07-30 | 2026-12-02 | 0.0% | 59 (2015-08-07, 2015-08-08, 2015-08-09 …) |
| flow_out_ex_eth | coinmetrics_api | 2015-07-30 | 2026-12-02 | 0.0% | 35 (2015-08-11, 2015-08-13, 2015-08-14 …) |
| block_count | coinmetrics_api | 2015-07-30 | 2026-12-02 | 0.0% | 0 |
| burn_implied_eth | dérivé coinmetrics (émission − Δoffre) | 2015-07-31 | 2026-12-02 | 0.0% | 59 (2020-12-02, 2022-05-01, 2022-05-12 …) |
| active_addresses_clean | dérivé (filtre v1 : 4× médiane 90 j) | 2015-07-31 | 2026-12-02 | 0.0% | 0 |
| defi_tvl_usd | defillama | 2017-09-27 | 2026-12-02 | 0.0% | 1 (2019-01-04) |
| defi_tvl_eth | dérivé (defillama / prix) | 2017-09-27 | 2026-12-02 | 0.0% | 0 |
| stablecoins_usd | defillama | 2017-11-29 | 2026-12-02 | 0.0% | 0 |
| l2_daa | growthepie | 2020-04-22 | 2026-12-02 | 0.0% | 5 (2020-04-24, 2020-09-24, 2020-09-25 …) |
| l2_tvl_usd | growthepie | 2020-05-31 | 2026-12-02 | 0.0% | 10 (2020-10-01, 2020-10-02, 2020-10-03 …) |
| l2_tvl_eth | growthepie | 2020-05-31 | 2026-12-02 | 0.0% | 11 (2020-10-01, 2020-10-02, 2020-10-03 …) |
| l2_txcount | growthepie | 2020-04-22 | 2026-12-02 | 0.0% | 5 (2020-04-22, 2020-04-23, 2020-04-24 …) |
| l2_chains_reporting | growthepie | 2020-04-22 | 2026-12-02 | 0.0% | 0 |
| burn_eth | MANQUANT (bigquery|dune|rpc) | — | — | 100 % | — |
| tips_eth | MANQUANT (bigquery|dune|rpc) | — | — | 100 % | — |
| gas_used | MANQUANT (bigquery|dune|rpc) | — | — | 100 % | — |
| gas_limit_mean | MANQUANT (bigquery|dune|rpc) | — | — | 100 % | — |
| blob_count | MANQUANT (bigquery|dune) | — | — | 100 % | — |
| blob_gas_used | MANQUANT (bigquery|dune) | — | — | 100 % | — |
| blob_fees_eth | MANQUANT (bigquery|dune) | — | — | 100 % | — |
| staked_eth | MANQUANT (beacon|dune) | — | — | 100 % | — |
| validators_active | MANQUANT (beacon) | — | — | 100 % | — |
| entry_queue | MANQUANT (beacon) | — | — | 100 % | — |
| exit_queue | MANQUANT (beacon) | — | — | 100 % | — |
| staking_apr | MANQUANT (beacon) | — | — | 100 % | — |
| mev_eth | MANQUANT (dune) | — | — | 100 % | — |
| econ_volume_adj_eth | MANQUANT (dune|bigquery) | — | — | 100 % | — |

## Remarques

- **Exchanges (Coin Metrics)** : l'API Community et le CSV GitHub donnent des valeurs différentes tous les jours pour `SplyExNtv`, `FlowInExNtv`, `FlowOutExNtv` (attribution d'adresses révisée ; ex. 2021-01-01 : 33,3 M ETH via l'API contre 18,5 M ETH dans le CSV utilisé par la v1). La v2 utilise l'API seule ; le CSV n'est qu'un repli complet, jamais mélangé jour par jour. Prix, adresses, frais, émission et offre sont identiques entre les deux sur 3 951 jours communs. En accès Community, ces métriques exchanges sont toutes marquées `flash` (provisoires) par Coin Metrics, y compris en 2015 : elles peuvent encore être révisées.
- **`burn_implied_eth`** = émission − Δoffre (Coin Metrics). C'est un diagnostic, pas la variable burn : il sert de recoupement quand la vraie source (BigQuery/Dune/RPC) est là.
- **`active_addresses_clean`** applique le filtre de la v1 (attaque DoS de fin 2016).
- **TVL** : DefiLlama la donne en USD, convertie ici en ETH-équivalent par le prix du jour ; growthepie fournit directement `tvl_eth`. Les deux mêlent tous les actifs, pas seulement l'ETH bloqué : l'offre liquide qui en découle est un minorant.
- **L2 (growthepie)** : somme des chaînes suivies hors `ethereum` ; la liste évolue (`l2_chains_reporting`), et `l2_daa` peut compter deux fois une adresse active sur plusieurs L2.

## Extractions en cache

- `coinmetrics_api/eth_daily` : extrait le 2026-12-03T12:30:36Z, 4144 lignes, 2015-07-30 → 2026-12-02
- `coinmetrics_csv/eth_daily` : extrait le 2026-12-03T12:30:36Z, 3951 lignes, 2015-07-30 → 2026-05-23
- `defillama/stablecoins_ethereum` : extrait le 2026-12-03T12:30:37Z, 3292 lignes, 2017-11-29 → 2026-12-03
- `defillama/tvl_ethereum` : extrait le 2026-12-03T12:30:37Z, 3355 lignes, 2017-09-27 → 2026-12-03
- `growthepie/export_by_chain` : extrait le 2026-12-03T12:30:40Z, 123091 lignes, 2020-01-01 → 2026-12-02

# Qualité des données — `eth_daily.parquet`

Généré le 2026-12-03 19:10 UTC. 4144 jours, du 2015-07-30 au 2026-12-02 (UTC).

## Contrôles de cohérence

- **ECHEC** — Offre(t) − Offre(t−1) ≈ émission − burn : avant EIP-1559 (burn = 0) : 99.91% des 2197 jours à ±50 ETH ; après EIP-1559, jours à burn mesuré : 96.61% des 1946 jours dans la tolérance (±50 ETH + 2% de l'émission) ; résidu médian -8.7 ETH/jour, cumulé -13,882 ETH (-0.30% du burn cumulé) ; pires jours : 2024-07-02 (-6,128), 2025-02-11 (-3,436), 2022-09-15 (+3,425)
- **OK** — burn_eth nul avant EIP-1559 (2021-08-05) : 2198 jours, tous nuls
- **OK** — blob_count nul avant Dencun (2024-03-13) : 331 jours, tous nuls
- **OK** — blob_fees_eth nul avant Dencun (2024-03-13) : 331 jours, tous nuls

## Sources à clé

- `bigquery` : extraction locale versionnée (`data/external/bigquery_daily.parquet`) (GOOGLE_APPLICATION_CREDENTIALS) → volume économique ajusté ; recoupement burn/blobs
  - `bq_deposits_n` : 2020-11-03 → 2021-12-31 (424 jours)
  - `bq_deposits_eth` : 2020-11-03 → 2021-12-31 (424 jours)
  - `bq_blocks` : 2021-07-01 → 2026-12-02 (1981 jours)
  - `bq_burn_base_eth` : 2021-07-01 → 2026-12-02 (1981 jours)
  - `bq_gas_used` : 2021-07-01 → 2026-12-02 (1981 jours)
  - `bq_blob_gas_used` : 2021-07-01 → 2026-12-02 (1981 jours)
  - `bq_withdrawals_eth` : 2021-07-01 → 2026-12-02 (1981 jours)
  - `bq_withdrawals_n` : 2021-07-01 → 2026-12-02 (1981 jours)
  - `bq_native_transfers_n` : 2015-08-07 → 2026-12-02 (4136 jours)
  - `bq_native_transfer_eth` : 2015-08-07 → 2026-12-02 (4136 jours)
- `dune` : MANQUANTE (DUNE_API_KEY) → MEV complet ; staking (dépôts) ; volume économique
- `beacon` : MANQUANTE (BEACONCHAIN_API_KEY ou ETH_BEACON_URL) → ETH staké, validateurs actifs, files d'entrée/sortie, rendement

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
| mev_relay_eth | relays mev-boost (minorant : historique variable selon le relay) | 2022-09-15 | 2026-12-02 | 0.0% | 32 (2022-11-08, 2022-11-09, 2022-11-10 …) |
| mev_relay_blocks | relays mev-boost (minorant : historique variable selon le relay) | 2022-09-15 | 2026-12-02 | 0.0% | 0 |
| mev_relay_block_share | dérivé (blocs couverts par les relays / blocs) | 2022-09-15 | 2026-12-02 | 0.0% | 0 |
| gas_used | rpc (jours complets depuis le bloc 15 500 000) | 2022-09-10 | 2023-08-13 | 2.1% | 0 |
| gas_limit_mean | rpc (jours complets depuis le bloc 15 500 000) | 2022-09-10 | 2023-08-13 | 2.1% | 0 |
| burn_base_eth | rpc (jours complets depuis le bloc 15 500 000) | 2022-09-10 | 2023-08-13 | 2.1% | 2 (2023-05-05, 2023-05-06) |
| blob_gas_used | rpc (jours complets depuis le bloc 15 500 000) | 2022-09-10 | 2023-08-13 | 2.1% | 0 |
| blob_count | rpc (jours complets depuis le bloc 15 500 000) | 2022-09-10 | 2023-08-13 | 2.1% | 0 |
| blob_fees_eth | rpc (jours complets depuis le bloc 15 500 000) | 2022-09-10 | 2023-08-13 | 2.1% | 0 |
| withdrawals_eth | rpc (jours complets depuis le bloc 15 500 000) | 2022-09-10 | 2023-08-13 | 2.1% | 23 (2023-04-12, 2023-04-13, 2023-04-14 …) |
| burn_eth | 0 avant EIP-1559 ; burn implicite Coin Metrics jusqu'au 1er jour RPC ; rpc ensuite | 2015-07-30 | 2026-12-02 | 0.0% | 64 (2022-05-01, 2022-05-12, 2023-05-05 …) |
| burn_measured | indicateur (1 = burn mesuré : RPC ou BigQuery ; 0 = implicite) | 2015-07-30 | 2026-12-02 | 0.0% | 0 |
| bq_deposits_n | bigquery (extraction locale, data/external) | 2020-11-03 | 2021-12-31 | 0.0% | 28 (2020-11-21, 2020-11-23, 2020-11-24 …) |
| bq_deposits_eth | bigquery (extraction locale, data/external) | 2020-11-03 | 2021-12-31 | 0.0% | 28 (2020-11-21, 2020-11-23, 2020-11-24 …) |
| bq_blocks | bigquery (extraction locale, data/external) | 2021-07-01 | 2026-12-02 | 0.0% | 0 |
| bq_burn_base_eth | bigquery (extraction locale, data/external) | 2021-07-01 | 2026-12-02 | 0.0% | 64 (2022-05-01, 2022-05-12, 2023-05-05 …) |
| bq_gas_used | bigquery (extraction locale, data/external) | 2021-07-01 | 2026-12-02 | 0.0% | 0 |
| bq_blob_gas_used | bigquery (extraction locale, data/external) | 2021-07-01 | 2026-12-02 | 0.0% | 0 |
| bq_withdrawals_eth | bigquery (extraction locale, data/external) | 2021-07-01 | 2026-12-02 | 0.0% | 83 (2023-04-12, 2023-04-13, 2023-04-14 …) |
| bq_withdrawals_n | bigquery (extraction locale, data/external) | 2021-07-01 | 2026-12-02 | 0.0% | 0 |
| bq_native_transfers_n | bigquery (extraction locale, data/external) | 2015-08-07 | 2026-12-02 | 0.0% | 0 |
| bq_native_transfer_eth | bigquery (extraction locale, data/external) | 2015-08-07 | 2026-12-02 | 0.0% | 39 (2015-08-07, 2015-08-08, 2015-08-13 …) |
| econ_volume_adj_eth | bigquery : transferts natifs réussis hors auto-envois (ETH) | 2015-08-07 | 2026-12-02 | 0.0% | 39 (2015-08-07, 2015-08-08, 2015-08-13 …) |
| tips_eth | MANQUANT (rpc + coinmetrics) | — | — | 100 % | — |
| staked_eth | MANQUANT (bigquery (dépôts − retraits) | beacon) | — | — | 100 % | — |
| validators_active | MANQUANT (beacon) | — | — | 100 % | — |
| entry_queue | MANQUANT (beacon) | — | — | 100 % | — |
| exit_queue | MANQUANT (beacon) | — | — | 100 % | — |
| staking_apr | MANQUANT (beacon) | — | — | 100 % | — |
| mev_eth | MANQUANT (dune) | — | — | 100 % | — |

## Remarques

- **Exchanges (Coin Metrics)** : l'API Community et le CSV GitHub donnent des valeurs différentes tous les jours pour `SplyExNtv`, `FlowInExNtv`, `FlowOutExNtv` (attribution d'adresses révisée ; ex. 2021-01-01 : 33,3 M ETH via l'API contre 18,5 M ETH dans le CSV utilisé par la v1). La v2 utilise l'API seule ; le CSV n'est qu'un repli complet, jamais mélangé jour par jour. Prix, adresses, frais, émission et offre sont identiques entre les deux sur 3 951 jours communs. En accès Community, ces métriques exchanges sont toutes marquées `flash` (provisoires) par Coin Metrics, y compris en 2015 : elles peuvent encore être révisées.
- **`burn_implied_eth`** = émission − Δoffre (Coin Metrics). C'est un diagnostic, pas la variable burn : il sert de recoupement quand la vraie source (BigQuery/Dune/RPC) est là.
- **Burn** : `burn_eth` = burn du base fee + frais de blobs, mesuré par le RPC public (blocs ≥ 15 500 000, historique antérieur élagué sur ce nœud). Entre EIP-1559 et le premier jour RPC complet, c'est le burn mesuré par BigQuery s'il a été extrait, sinon le burn implicite de l'offre (`burn_measured` = 0) ; l'identité d'offre n'est contrôlée que sur les jours mesurés (elle serait vraie par construction ailleurs). Avant EIP-1559, `burn_eth` = 0 par définition : le contrôle « burn nul avant EIP-1559 » est donc trivial ici.
- **Identité d'offre (échec assumé, non maquillé)** : le seuil de 99 % des jours n'est pas atteint après EIP-1559. Les écarts sont des jours isolés (±100 à ±500 ETH, plus 2022-09-15, jour du Merge, incohérent dans Coin Metrics lui-même, et 2024-07-02 à −6 128 ETH), pas une dérive : le résidu cumulé reste de l'ordre de 0,3 % du burn cumulé (détail dans le contrôle ci-dessus). Avant le Merge, le résidu est d'environ +45 à +50 ETH/jour de façon systématique (burn mesuré > burn implicite Coin Metrics), pas encore expliqué. Le burn lui-même n'est pas en cause : BigQuery et le RPC concordent à 1e-12 ETH près sur tous les jours communs ; l'écart vient de l'offre ou de l'émission Coin Metrics.
- **BigQuery** : extraction locale (`scripts/bigquery_extract.py`), agrégats journaliers. Retraits de staking et gas identiques au RPC sur les jours communs. Les dépôts de staking sont extraits par tranches (la table `logs` coûte ~300 Go de quota par an d'historique) : couverture partielle indiquée ci-dessus. `econ_volume_adj_eth` = transferts natifs réussis hors auto-envois ; il culmine en 2017 (jusqu'à 46 M ETH/jour, mouvements internes de plateformes probables) : à filtrer dans le modèle.
- **Prix du blob gas** : recalculé depuis `excessBlobGas` avec le calendrier des forks de go-ethereum (Cancun, Prague/Osaka, BPO1, BPO2) ; identique à `eth_feeHistory` sur 1 024 blocs récents vérifiés (le nœud refuse `eth_feeHistory` sur les blocs anciens).
- **`active_addresses_clean`** applique le filtre de la v1 (attaque DoS de fin 2016).
- **TVL** : DefiLlama la donne en USD, convertie ici en ETH-équivalent par le prix du jour ; growthepie fournit directement `tvl_eth`. Les deux mêlent tous les actifs, pas seulement l'ETH bloqué : l'offre liquide qui en découle est un minorant.
- **MEV par les relays** (repli) : chaque relay ne sert qu'une partie de son historique (profondeur en cache : flashbots depuis le 2022-09-15; ultrasound depuis le 2022-11-25; agnostic depuis le 2026-11-26; bloxroute_regulated depuis le 2024-03-20; aestus depuis le 2026-02-05; titan depuis le 2024-12-08) ; les relays disparus sont absents. `mev_relay_eth` est donc un minorant, et `mev_relay_block_share` mesure la part des blocs couverts chaque jour.
- **L2 (growthepie)** : somme des chaînes suivies hors `ethereum` ; la liste évolue (`l2_chains_reporting`), et `l2_daa` peut compter deux fois une adresse active sur plusieurs L2.

## Extractions en cache

- `coinmetrics_api/eth_daily` : extrait le 2026-12-03T12:30:36Z, 4144 lignes, 2015-07-30 → 2026-12-02
- `coinmetrics_csv/eth_daily` : extrait le 2026-12-03T12:30:36Z, 3951 lignes, 2015-07-30 → 2026-05-23
- `defillama/stablecoins_ethereum` : extrait le 2026-12-03T12:30:37Z, 3292 lignes, 2017-11-29 → 2026-12-03
- `defillama/tvl_ethereum` : extrait le 2026-12-03T12:30:37Z, 3355 lignes, 2017-09-27 → 2026-12-03
- `growthepie/export_by_chain` : extrait le 2026-12-03T12:30:40Z, 123091 lignes, 2020-01-01 → 2026-12-02
- `mevboost/aestus` : extrait le 2026-12-03T13:01:23Z, 450219 lignes, ? → ?
- `mevboost/agnostic` : extrait le 2026-12-03T12:34:58Z, 1437 lignes, ? → ?
- `mevboost/bloxroute_regulated` : extrait le 2026-12-03T16:00:48Z, 2269897 lignes, ? → ?
- `mevboost/flashbots` : extrait le 2026-12-03T13:35:05Z, 1945374 lignes, ? → ?
- `mevboost/titan` : extrait le 2026-12-03T14:53:21Z, 1795684 lignes, ? → ?
- `mevboost/ultrasound` : extrait le 2026-12-03T19:10:54Z, 5133019 lignes, ? → ?

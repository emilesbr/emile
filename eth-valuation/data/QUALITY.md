# Qualité des données — `eth_daily.parquet`

Généré le 2026-12-03 15:13 UTC. 4144 jours, du 2015-07-30 au 2026-12-02 (UTC).

## Contrôles de cohérence

- **ECHEC** — Offre(t) − Offre(t−1) ≈ émission − burn : avant EIP-1559 (burn = 0) : 99.91% des 2197 jours à ±50 ETH ; après EIP-1559, jours à burn mesuré : 92.31% des 13 jours dans la tolérance (±50 ETH + 2% de l'émission)
- **OK** — burn_eth nul avant EIP-1559 (2021-08-05) : 2198 jours, tous nuls
- **OK** — blob_count nul avant Dencun (2024-03-13) : 13 jours, tous nuls
- **OK** — blob_fees_eth nul avant Dencun (2024-03-13) : 13 jours, tous nuls

## Sources à clé

- `bigquery` : MANQUANTE (GOOGLE_APPLICATION_CREDENTIALS) → volume économique ajusté ; recoupement burn/blobs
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
| mev_relay_eth | relays mev-boost (minorant : historique variable selon le relay) | 2022-09-15 | 2026-12-02 | 0.0% | 36 (2022-11-08, 2022-11-09, 2022-11-10 …) |
| mev_relay_blocks | relays mev-boost (minorant : historique variable selon le relay) | 2022-09-15 | 2026-12-02 | 0.0% | 0 |
| mev_relay_block_share | dérivé (blocs couverts par les relays / blocs) | 2022-09-15 | 2026-12-02 | 0.0% | 0 |
| gas_used | rpc (jours complets depuis le bloc 15 500 000) | 2022-09-10 | 2022-09-25 | 18.8% | 0 |
| gas_limit_mean | rpc (jours complets depuis le bloc 15 500 000) | 2022-09-10 | 2022-09-25 | 18.8% | 0 |
| burn_base_eth | rpc (jours complets depuis le bloc 15 500 000) | 2022-09-10 | 2022-09-25 | 18.8% | 0 |
| blob_gas_used | rpc (jours complets depuis le bloc 15 500 000) | 2022-09-10 | 2022-09-25 | 18.8% | 0 |
| blob_count | rpc (jours complets depuis le bloc 15 500 000) | 2022-09-10 | 2022-09-25 | 18.8% | 0 |
| blob_fees_eth | rpc (jours complets depuis le bloc 15 500 000) | 2022-09-10 | 2022-09-25 | 18.8% | 0 |
| withdrawals_eth | rpc (jours complets depuis le bloc 15 500 000) | 2022-09-10 | 2022-09-25 | 18.8% | 0 |
| burn_eth | 0 avant EIP-1559 ; burn implicite Coin Metrics jusqu'au 1er jour RPC ; rpc ensuite | 2015-07-30 | 2022-09-25 | 0.1% | 2 (2022-05-01, 2022-05-12) |
| burn_measured | indicateur (1 = burn mesuré : RPC ou BigQuery ; 0 = implicite) | 2015-07-30 | 2026-12-02 | 0.0% | 0 |
| tips_eth | MANQUANT (rpc + coinmetrics) | — | — | 100 % | — |
| staked_eth | MANQUANT (bigquery (dépôts − retraits) | beacon) | — | — | 100 % | — |
| validators_active | MANQUANT (beacon) | — | — | 100 % | — |
| entry_queue | MANQUANT (beacon) | — | — | 100 % | — |
| exit_queue | MANQUANT (beacon) | — | — | 100 % | — |
| staking_apr | MANQUANT (beacon) | — | — | 100 % | — |
| mev_eth | MANQUANT (dune) | — | — | 100 % | — |
| econ_volume_adj_eth | MANQUANT (bigquery) | — | — | 100 % | — |

## Remarques

- **Exchanges (Coin Metrics)** : l'API Community et le CSV GitHub donnent des valeurs différentes tous les jours pour `SplyExNtv`, `FlowInExNtv`, `FlowOutExNtv` (attribution d'adresses révisée ; ex. 2021-01-01 : 33,3 M ETH via l'API contre 18,5 M ETH dans le CSV utilisé par la v1). La v2 utilise l'API seule ; le CSV n'est qu'un repli complet, jamais mélangé jour par jour. Prix, adresses, frais, émission et offre sont identiques entre les deux sur 3 951 jours communs. En accès Community, ces métriques exchanges sont toutes marquées `flash` (provisoires) par Coin Metrics, y compris en 2015 : elles peuvent encore être révisées.
- **`burn_implied_eth`** = émission − Δoffre (Coin Metrics). C'est un diagnostic, pas la variable burn : il sert de recoupement quand la vraie source (BigQuery/Dune/RPC) est là.
- **Burn** : `burn_eth` = burn du base fee + frais de blobs, mesuré par le RPC public (blocs ≥ 15 500 000, historique antérieur élagué sur ce nœud). Entre EIP-1559 et le premier jour RPC complet, c'est le burn mesuré par BigQuery s'il a été extrait, sinon le burn implicite de l'offre (`burn_measured` = 0) ; l'identité d'offre n'est contrôlée que sur les jours mesurés (elle serait vraie par construction ailleurs). Avant EIP-1559, `burn_eth` = 0 par définition : le contrôle « burn nul avant EIP-1559 » est donc trivial ici.
- **Écart d'identité à expliquer** : sur les premiers jours mesurés (sept. 2022), Δoffre − (émission − burn) vaut environ +45 ETH/jour de façon systématique (burn mesuré > burn implicite Coin Metrics), avant comme après le Merge ; dans la tolérance, mais pas encore expliqué. Le jour du Merge (2022-09-15) est incohérent dans Coin Metrics lui-même (burn implicite négatif) et sort de la tolérance.
- **Prix du blob gas** : recalculé depuis `excessBlobGas` avec le calendrier des forks de go-ethereum (Cancun, Prague/Osaka, BPO1, BPO2) ; identique à `eth_feeHistory` sur 1 024 blocs récents vérifiés (le nœud refuse `eth_feeHistory` sur les blocs anciens).
- **`active_addresses_clean`** applique le filtre de la v1 (attaque DoS de fin 2016).
- **TVL** : DefiLlama la donne en USD, convertie ici en ETH-équivalent par le prix du jour ; growthepie fournit directement `tvl_eth`. Les deux mêlent tous les actifs, pas seulement l'ETH bloqué : l'offre liquide qui en découle est un minorant.
- **MEV par les relays** (repli) : profondeur d'historique constatée le 2026-12-03 — Flashbots jusqu'au Merge ; Ultrasound jusqu'au slot 8 M au moins ; Titan et bloXroute (regulated) jusqu'au slot 12 M au moins ; Aestus et Agnostic quelques jours seulement ; relays disparus absents. `mev_relay_eth` est donc un minorant, et `mev_relay_block_share` mesure la part des blocs couverts chaque jour.
- **L2 (growthepie)** : somme des chaînes suivies hors `ethereum` ; la liste évolue (`l2_chains_reporting`), et `l2_daa` peut compter deux fois une adresse active sur plusieurs L2.

## Extractions en cache

- `coinmetrics_api/eth_daily` : extrait le 2026-12-03T12:30:36Z, 4144 lignes, 2015-07-30 → 2026-12-02
- `coinmetrics_csv/eth_daily` : extrait le 2026-12-03T12:30:36Z, 3951 lignes, 2015-07-30 → 2026-05-23
- `defillama/stablecoins_ethereum` : extrait le 2026-12-03T12:30:37Z, 3292 lignes, 2017-11-29 → 2026-12-03
- `defillama/tvl_ethereum` : extrait le 2026-12-03T12:30:37Z, 3355 lignes, 2017-09-27 → 2026-12-03
- `growthepie/export_by_chain` : extrait le 2026-12-03T12:30:40Z, 123091 lignes, 2020-01-01 → 2026-12-02
- `mevboost/aestus` : extrait le 2026-12-03T13:01:23Z, 450219 lignes, ? → ?
- `mevboost/agnostic` : extrait le 2026-12-03T12:34:58Z, 1437 lignes, ? → ?
- `mevboost/bloxroute_regulated` : extrait le 2026-12-03T15:12:11Z, 1750000 lignes, ? → ?
- `mevboost/flashbots` : extrait le 2026-12-03T13:35:05Z, 1945374 lignes, ? → ?
- `mevboost/titan` : extrait le 2026-12-03T14:53:21Z, 1795684 lignes, ? → ?
- `mevboost/ultrasound` : extrait le 2026-12-03T15:11:00Z, 2280000 lignes, ? → ?

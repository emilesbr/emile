# Valorisation ETH — v1

Données : 2016-01-20 → 2026-05-23 (3777 jours, 540 semaines)

## Dernier point (2026-05-23)

- Prix observé : 2,116 $
- A. Frais capitalisés (r−g=7%) : 30 $ | net d'émission : -224 $ | P/E frais : 993
- B. Monétaire (vélocité médiane 2.21) : 1,091 $
- C. Metcalfe (α = 1.49, R² = 0.84) : 2,327 $
- Synthèse (R² = 0.96) : 3,609 $

## Régression de synthèse (hebdo, HAC)

```
==============================================================================
                 coef    std err          z      P>|z|      [0.025      0.975]
------------------------------------------------------------------------------
const        -10.2103      2.311     -4.418      0.000     -14.740      -5.681
lnFees         0.2479      0.061      4.044      0.000       0.128       0.368
lnAdr          0.3572      0.455      0.785      0.432      -0.534       1.249
lnTx           0.7672      0.539      1.423      0.155      -0.289       1.824
ExShare       -9.1234      1.810     -5.040      0.000     -12.672      -5.575
NetIss        15.8865      3.789      4.193      0.000       8.460      23.313
EIP-1559       0.7858      0.165      4.772      0.000       0.463       1.109
Merge          0.3595      0.215      1.673      0.094      -0.062       0.781
Dencun         0.8504      0.131      6.487      0.000       0.593       1.107
==============================================================================
```

## ADF (p-valeur niveau / différence)

- lnP : 0.128 / 0.000
- lnFees : 0.277 / 0.000
- lnAdr : 0.048 / 0.000
- lnTx : 0.182 / 0.000
- ExShare : 0.135 / 0.001
- NetIss : 0.115 / 0.000

## Johansen (lags=4)

Rang de cointégration à 5 % : 2

Trace : r≤0: 56.2 (cv 47.9), r≤1: 30.1 (cv 29.8), r≤2: 12.1 (cv 15.5), r≤3: 5.5 (cv 3.8)

VECM estimé avec rang 1. Vecteur de cointégration normalisé sur lnP : lnP=+1.000, lnFees=-0.482, lnAdr=-3.700, ExShare=-19.661
Coefficients d'ajustement (alpha) : lnP=+0.0041, lnFees=-0.0006, lnAdr=+0.0022, ExShare=+0.0001

## Granger (p-valeur min, 1–4 semaines)

- Frais → Prix : 0.090
- Prix → Frais : 0.000
- Adresses → Prix : 0.005
- Prix → Adresses : 0.000
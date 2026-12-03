"""
Modèle de valorisation ETH — version 1
Données : Coin Metrics Community (github.com/coinmetrics/data, csv/eth.csv), pas journalier.

Blocs :
  A. Flux ("owner earnings") : frais annualisés − émission, capitalisés à (r − g)
  B. Monétaire (MV = PQ)     : proxy PQ = flux on-chain vers/depuis exchanges, vélocité médiane
  C. Réseau (Metcalfe gén.)  : ln(Cap) = a + α ln(adresses actives)
  Synthèse : régression log-log (HAC) + ADF + Johansen + VECM + Granger, données hebdo.

Variables absentes en v1 (cf. prompt Claude Code) : burn vs tips, staking, blobs, MEV,
stablecoins, TVL DeFi/L2, données après la dernière date du fichier.

Usage : python eth_valuation_v1.py chemin/vers/eth.csv dossier_sortie
"""
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import statsmodels.api as sm
from statsmodels.tsa.stattools import adfuller, grangercausalitytests
from statsmodels.tsa.vector_ar.vecm import coint_johansen, VECM, select_order

warnings.filterwarnings("ignore")

CSV = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("eth.csv")
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("out")
OUT.mkdir(parents=True, exist_ok=True)

R_MINUS_G = 0.07          # taux d'actualisation net de croissance (scénario central)
START = "2016-01-01"
EVENTS = {"EIP-1559": "2021-08-05", "Merge": "2022-09-15", "Dencun": "2024-03-13"}

# ---------------------------------------------------------------- données
cols = ["time", "PriceUSD", "AdrActCnt", "TxCnt", "FeeTotNtv", "IssTotNtv",
        "SplyCur", "SplyExNtv", "FlowInExNtv", "FlowOutExNtv"]
d = pd.read_csv(CSV, usecols=cols, parse_dates=["time"]).set_index("time")
d = d.loc[START:].dropna(subset=["PriceUSD", "AdrActCnt", "FeeTotNtv", "IssTotNtv", "SplyCur"])
d["Cap"] = d.PriceUSD * d.SplyCur

# nettoyage : attaque DoS de fin 2016 (création massive de comptes) -> valeurs aberrantes
med = d.AdrActCnt.rolling(90, min_periods=30, center=True).median()
d.loc[d.AdrActCnt > 4 * med, "AdrActCnt"] = np.nan
d["AdrActCnt"] = d.AdrActCnt.interpolate(limit_area="inside")

# lissage 30 j pour les séries d'activité
for c in ["AdrActCnt", "TxCnt", "FeeTotNtv", "IssTotNtv", "FlowInExNtv", "FlowOutExNtv"]:
    d[c + "_30"] = d[c].rolling(30, min_periods=20).mean()
d = d.dropna(subset=["AdrActCnt_30"])

# ---------------------------------------------------------------- Bloc A
d["FeesUSD_yr"] = d.FeeTotNtv_30 * 365 * d.PriceUSD
d["IssUSD_yr"] = d.IssTotNtv_30 * 365 * d.PriceUSD
d["Earn_yr"] = d.FeesUSD_yr - d.IssUSD_yr                      # gains nets de dilution
d["P_A_fees"] = d.FeesUSD_yr / R_MINUS_G / d.SplyCur           # brut (frais seuls)
d["P_A_net"] = d.Earn_yr / R_MINUS_G / d.SplyCur                 # négatif si émission > frais
d["PE_fees"] = d.Cap / d.FeesUSD_yr
d["NetIssRate"] = (d.IssTotNtv_30 * 365) / d.SplyCur           # émission brute annualisée / offre

# ---------------------------------------------------------------- Bloc B
d["PQ_proxy"] = (d.FlowInExNtv_30 + d.FlowOutExNtv_30) * 365 * d.PriceUSD
d["Velocity"] = d.PQ_proxy / d.Cap
v_med = d.Velocity.median()
d["P_B"] = d.PQ_proxy / (v_med * d.SplyCur)

# ---------------------------------------------------------------- Bloc C
X = sm.add_constant(np.log(d.AdrActCnt_30))
mC = sm.OLS(np.log(d.Cap), X).fit(cov_type="HAC", cov_kwds={"maxlags": 30})
d["P_C"] = np.exp(mC.fittedvalues) / d.SplyCur
alpha = mC.params.iloc[1]

# ---------------------------------------------------------------- Synthèse (hebdo)
w = d.resample("W").last()
w["lnP"] = np.log(w.PriceUSD)
w["lnFees"] = np.log(w.FeeTotNtv_30)          # frais en ETH : évite le prix des deux côtés
w["lnAdr"] = np.log(w.AdrActCnt_30)
w["lnTx"] = np.log(w.TxCnt_30)
w["ExShare"] = w.SplyExNtv / w.SplyCur
w["NetIss"] = w.NetIssRate
for k, v in EVENTS.items():
    w[k] = (w.index >= v).astype(int)
w = w.dropna(subset=["lnP", "lnFees", "lnAdr", "lnTx", "ExShare", "NetIss"])

regs = ["lnFees", "lnAdr", "lnTx", "ExShare", "NetIss"] + list(EVENTS)
mS = sm.OLS(w.lnP, sm.add_constant(w[regs])).fit(cov_type="HAC", cov_kwds={"maxlags": 8})
w["P_S"] = np.exp(mS.fittedvalues)

# Racines unitaires
adf = {}
for c in ["lnP", "lnFees", "lnAdr", "lnTx", "ExShare", "NetIss"]:
    adf[c] = (adfuller(w[c], autolag="AIC")[1], adfuller(w[c].diff().dropna(), autolag="AIC")[1])

# Johansen + VECM sur le noyau (prix, frais, adresses, part sur exchanges)
core = w[["lnP", "lnFees", "lnAdr", "ExShare"]]
lag = max(1, select_order(core, maxlags=8, deterministic="ci").aic)
joh = coint_johansen(core, det_order=0, k_ar_diff=lag)
rank = next((i for i, (st, cv) in enumerate(zip(joh.lr1, joh.cvt[:, 1])) if st < cv), len(joh.lr1))  # test séquentiel 5 %
vecm_txt = ""
if rank > 0:
    # rang 1 imposé pour un vecteur interprétable (relation prix-fondamentaux principale)
    vm = VECM(core, k_ar_diff=lag, coint_rank=1, deterministic="ci").fit()
    beta = vm.beta[:, 0] / vm.beta[0, 0]
    alpha_adj = vm.alpha[:, 0]
    vecm_txt = ("VECM estimé avec rang 1. Vecteur de cointégration normalisé sur lnP : "
                + ", ".join(f"{n}={b:+.3f}" for n, b in zip(core.columns, beta))
                + "\nCoefficients d'ajustement (alpha) : "
                + ", ".join(f"{n}={a:+.4f}" for n, a in zip(core.columns, alpha_adj)))

# Granger (différences, 4 semaines)
dw = w[["lnP", "lnFees", "lnAdr"]].diff().dropna()
def gr(y, x):
    r = grangercausalitytests(dw[[y, x]], maxlag=4)
    return min(r[l][0]["ssr_ftest"][1] for l in r)
granger = {
    "Frais → Prix": gr("lnP", "lnFees"), "Prix → Frais": gr("lnFees", "lnP"),
    "Adresses → Prix": gr("lnP", "lnAdr"), "Prix → Adresses": gr("lnAdr", "lnP"),
}

# ---------------------------------------------------------------- sorties
last = d.iloc[-1]
lw = w.iloc[-1]
rep = []
rep.append(f"# Valorisation ETH — v1\n\nDonnées : {d.index.min().date()} → {d.index.max().date()} "
           f"({len(d)} jours, {len(w)} semaines)\n")
rep.append(f"## Dernier point ({d.index.max().date()})\n")
rep.append(f"- Prix observé : {last.PriceUSD:,.0f} $")
rep.append(f"- A. Frais capitalisés (r−g={R_MINUS_G:.0%}) : {last.P_A_fees:,.0f} $ "
           f"| net d'émission : {last.P_A_net:,.0f} $ | P/E frais : {last.PE_fees:,.0f}")
rep.append(f"- B. Monétaire (vélocité médiane {v_med:.2f}) : {last.P_B:,.0f} $")
rep.append(f"- C. Metcalfe (α = {alpha:.2f}, R² = {mC.rsquared:.2f}) : {last.P_C:,.0f} $")
rep.append(f"- Synthèse (R² = {mS.rsquared:.2f}) : {lw.P_S:,.0f} $\n")
rep.append("## Régression de synthèse (hebdo, HAC)\n\n```\n" + mS.summary().tables[1].as_text() + "\n```\n")
rep.append("## ADF (p-valeur niveau / différence)\n")
rep += [f"- {k} : {a:.3f} / {b:.3f}" for k, (a, b) in adf.items()]
rep.append(f"\n## Johansen (lags={lag})\n\nRang de cointégration à 5 % : {rank}\n")
rep.append("Trace : " + ", ".join(f"r≤{i}: {s:.1f} (cv {cv:.1f})"
                                   for i, (s, cv) in enumerate(zip(joh.lr1, joh.cvt[:, 1]))))
if vecm_txt:
    rep.append("\n" + vecm_txt)
rep.append("\n## Granger (p-valeur min, 1–4 semaines)\n")
rep += [f"- {k} : {p:.3f}" for k, p in granger.items()]
(OUT / "resultats_v1.md").write_text("\n".join(rep), encoding="utf-8")

# Graphique
fig, ax = plt.subplots(figsize=(10, 5.5))
ax.plot(d.index, d.PriceUSD, color="#111", lw=1.6, label="Prix observé")
ax.plot(d.index, d.P_A_fees, color="#2a6fdb", lw=1, label="A. Frais capitalisés")
ax.plot(d.index, d.P_B, color="#e07b00", lw=1, label="B. Monétaire")
ax.plot(d.index, d.P_C, color="#1a9e5c", lw=1, label="C. Metcalfe")
ax.plot(w.index, w.P_S, color="#c2185b", lw=1.4, ls="--", label="Synthèse")
for k, v in EVENTS.items():
    ax.axvline(pd.Timestamp(v), color="#999", lw=0.7, ls=":")
    ax.text(pd.Timestamp(v), ax.get_ylim()[1] if False else d.PriceUSD.max() * 3, k,
            fontsize=8, color="#666", rotation=90, va="top")
ax.set_yscale("log")
ax.set_ylabel("USD par ETH (échelle log)")
ax.set_title("ETH — prix observé et valeurs modèles (v1)")
ax.legend(frameon=False, fontsize=9, loc="lower right")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(OUT / "valorisation_eth_v1.png", dpi=160)

d.to_csv(OUT / "series_journalieres_v1.csv")
print("\n".join(rep))

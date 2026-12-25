# -*- coding: utf-8 -*-
"""
02_clean.py — Partie 4 : nettoyage.

Entrée  : le fichier brut le plus récent data/raw/laptops_raw_*.csv (lu, jamais modifié)
Sorties : data/clean/laptops_clean.csv
          outputs/manquants_bruts.csv, outputs/manquants_apres_parsing.csv,
          outputs/comparaison_imputation.csv, outputs/aberrants.csv,
          outputs/bilan_nettoyage.csv, report/figures/fig_imputation.png,
          report/figures/fig_aberrants.png
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.ensemble import IsolationForest
from sklearn.impute import KNNImputer
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent))
import laptops_lib as L  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT, FIG = ROOT / "outputs", ROOT / "report" / "figures"
CLEAN = ROOT / "data" / "clean" / "laptops_clean.csv"

# Variables numériques de caractéristiques à imputer (le prix, lui, n'est JAMAIS
# imputé : c'est la variable qui sert à répondre à la question).
SPEC_NUM = ["cpu_tier", "cpu_generation", "ram_go", "stockage_go", "ecran_pouces",
            "pixels_mp", "frequence_hz", "gpu_vram_go", "garantie_mois"]
# Au-delà de ce taux de manquants, une variable n'est pas imputée (on inventerait
# plus qu'on n'observe) : elle reste dans le fichier mais hors analyse.
MAX_MISSING_TO_IMPUTE = 0.40


def impute_knn(df: pd.DataFrame, cols: list[str], k: int = 5) -> pd.DataFrame:
    """kNN sur variables standardisées + prix en log (le prix aide à retrouver
    une spec manquante : à prix proche, configuration proche -> hypothèse MAR)."""
    X = df[cols].copy()
    X["_logprix"] = np.log(df["prix_mad"])
    sc = StandardScaler()
    Z = pd.DataFrame(sc.fit_transform(X), columns=X.columns, index=X.index)
    Z = pd.DataFrame(KNNImputer(n_neighbors=k).fit_transform(Z), columns=X.columns, index=X.index)
    back = pd.DataFrame(sc.inverse_transform(Z), columns=X.columns, index=X.index)[cols]
    # Variables discrètes : on arrondit à une valeur possible
    for c in ("cpu_tier", "cpu_generation", "ram_go", "garantie_mois", "frequence_hz", "gpu_vram_go"):
        if c in back:
            back[c] = back[c].round()
    return back


def main():
    plt = L.plot_style()
    OUT.mkdir(exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    raw_path = L.latest_raw(ROOT / "data" / "raw")
    raw = pd.read_csv(raw_path, dtype=str)
    print(f"Fichier brut : {raw_path.name} — {raw.shape[0]} lignes, {raw.shape[1]} colonnes")
    bilan = {"lignes": [len(raw)], "doublons": [int(raw.duplicated("url").sum())]}

    # ---------------- 4.2 (a) manquants du fichier brut, y compris cachés ----
    L.hidden_missing_report(raw).to_csv(OUT / "manquants_bruts.csv", index=False)

    # ---------------- 4.1 formats : texte -> nombres, unités, catégories -------
    df = L.parse_raw(raw)
    # Doublons : même URL, puis même modèle au même prix (fiche dupliquée)
    df = df.drop_duplicates("url").drop_duplicates(["nom", "prix_mad"])
    # Sans prix, une ligne ne peut pas répondre à la question : suppression
    n_no_price = int(df["prix_mad"].isna().sum())
    df = df[df["prix_mad"].notna()].reset_index(drop=True)
    print(f"Lignes sans prix supprimées : {n_no_price} ; reste {len(df)}")

    miss = df.isna().mean().mul(100).round(1).rename("taux_%").to_frame()
    miss["n"] = df.isna().sum()
    miss.sort_values("taux_%", ascending=False).to_csv(OUT / "manquants_apres_parsing.csv")
    bilan["manquants"] = [int(df[SPEC_NUM].isna().sum().sum())]
    print("\nManquants après parsing (%) :\n", miss["taux_%"][miss["taux_%"] > 0].sort_values(ascending=False).to_string())

    # Mécanisme probable (testé ici sur le prix, documenté dans le rapport) :
    # si les lignes où la spec manque ont un prix différent, le manque dépend
    # d'une variable observée -> MAR plutôt que MCAR.
    mech = []
    for c in SPEC_NUM + ["poids_kg", "autonomie_h"]:
        m = df[c].isna()
        if 3 <= m.sum() <= len(df) - 3:
            p = stats.mannwhitneyu(df.loc[m, "prix_mad"], df.loc[~m, "prix_mad"]).pvalue
            mech.append({"variable": c, "taux_%": round(100 * m.mean(), 1),
                         "prix_median_si_manquant": df.loc[m, "prix_mad"].median(),
                         "prix_median_si_present": df.loc[~m, "prix_mad"].median(),
                         "p_value_MannWhitney": round(p, 4),
                         "lecture": "MAR probable (lié au prix)" if p < 0.05 else "compatible MCAR"})
    pd.DataFrame(mech).to_csv(OUT / "mecanisme_manquants.csv", index=False)

    # ---------------- 4.2 (b) comparer 3 traitements --------------------------
    to_impute = [c for c in SPEC_NUM if df[c].isna().mean() <= MAX_MISSING_TO_IMPUTE]
    dropped_vars = [c for c in SPEC_NUM if c not in to_impute]
    listwise = df.dropna(subset=to_impute)
    med = df[to_impute].fillna(df[to_impute].median())
    knn = impute_knn(df, to_impute)
    comp = []
    for c in to_impute:
        obs = df[c].dropna()
        for nom, s in (("suppression", listwise[c]), ("mediane", med[c]), ("kNN", knn[c])):
            comp.append({"variable": c, "traitement": nom, "n": len(s),
                         "moyenne": round(s.mean(), 2), "ecart_type": round(s.std(), 2),
                         "ecart_type_observe": round(obs.std(), 2),
                         "KS_vs_observe": round(stats.ks_2samp(obs, s).statistic, 3)})
    comp = pd.DataFrame(comp)
    comp.to_csv(OUT / "comparaison_imputation.csv", index=False)
    print(f"\nSuppression des lignes incomplètes : {len(df)} -> {len(listwise)} lignes")

    # Figure : les 2 variables les plus manquantes parmi les imputées
    show = df[to_impute].isna().mean().sort_values(ascending=False).index[:2].tolist()
    fig, axes = plt.subplots(1, len(show), figsize=(10, 3.6), squeeze=False)
    for ax, c in zip(axes[0], show):
        bins = np.histogram_bin_edges(df[c].dropna(), bins=15)
        ax.hist(df[c].dropna(), bins=bins, alpha=.55, label="observé", color=L.PALETTE[0])
        ax.hist(med[c], bins=bins, histtype="step", lw=2, label="médiane", color=L.PALETTE[1])
        ax.hist(knn[c], bins=bins, histtype="step", lw=2, ls="--", label="kNN", color=L.PALETTE[2])
        ax.set(title=f"{c} : imputation par médiane vs kNN",
               xlabel=c, ylabel="Nombre de laptops")
        ax.legend()
    fig.tight_layout()
    fig.savefig(FIG / "fig_imputation.png")
    plt.close(fig)

    # Choix retenu : kNN pour les specs numériques (respecte la distribution et
    # exploite le lien prix/spec), mode pour les catégorielles (peu de manquants).
    df[to_impute] = knn
    for c in ["ram_type", "os", "cpu_marque", "gpu_dedie"]:
        if df[c].isna().any():
            df[c] = df[c].fillna(df[c].mode().iloc[0])
    print(f"Variables non imputées (> {MAX_MISSING_TO_IMPUTE:.0%} manquants) : {dropped_vars + ['poids_kg', 'autonomie_h']}")

    # ---------------- 4.3 valeurs aberrantes : IQR + Isolation Forest ---------
    rep = []
    for c in ["prix_mad", "ram_go", "stockage_go", "ecran_pouces"]:
        q1, q3 = df[c].quantile([.25, .75])
        lo, hi = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
        flag = ~df[c].between(lo, hi)
        df[f"iqr_{c}"] = flag
        rep.append({"methode": "IQR 1,5", "variable": c, "borne_basse": round(lo, 1),
                    "borne_haute": round(hi, 1), "n_aberrants": int(flag.sum())})
    feats = ["cpu_tier", "ram_go", "stockage_go", "pixels_mp", "gpu_vram_go"]
    X = StandardScaler().fit_transform(np.column_stack([np.log(df["prix_mad"]), np.log2(df[feats[1]]),
                                                        np.log2(df[feats[2]]), df[[feats[0], feats[3], feats[4]]]]))
    iso = IsolationForest(contamination=0.05, random_state=42).fit(X)
    df["iforest_score"] = -iso.score_samples(X)
    df["iforest_aberrant"] = iso.predict(X) == -1
    rep.append({"methode": "Isolation Forest (5 %)", "variable": "prix+specs",
                "borne_basse": None, "borne_haute": None, "n_aberrants": int(df["iforest_aberrant"].sum())})
    pd.DataFrame(rep).to_csv(OUT / "aberrants_resume.csv", index=False)

    # Examen au cas par cas : une ERREUR se repère par une incohérence interne
    # (GPU dédié >= 6 Go vendu < 4 000 MAD, ou laptop < 1 500 MAD). Un PC
    # d'occasion ancien et bon marché n'est PAS une erreur : c'est un cas réel.
    sus = df[df["iforest_aberrant"] | df["iqr_prix_mad"]].copy()
    incoherent = ((sus["gpu_vram_go"] >= 6) & (sus["prix_mad"] < 4000)) | (sus["prix_mad"] < 1500)
    sus["diagnostic"] = np.where(
        incoherent, "Erreur probable (prix incohérent avec la config) -> retirer",
        np.where(sus["prix_mad"] > df["prix_mad"].median(),
                 "Cas rare réel (config haut de gamme) -> conserver, log du prix",
                 "Cas rare réel (ancienne génération / occasion) -> conserver"))
    sus.sort_values("iforest_score", ascending=False)[
        ["nom", "prix_mad", "cpu_tier", "ram_go", "stockage_go", "gpu_vram_go", "etat",
         "iqr_prix_mad", "iforest_aberrant", "iforest_score", "diagnostic"]
    ].to_csv(OUT / "aberrants.csv", index=False)
    errors = sus.index[sus["diagnostic"].str.startswith("Erreur")]
    df = df.drop(index=errors).reset_index(drop=True)
    bilan["aberrants_traites"] = [len(errors)]
    print(f"Aberrants : IQR prix={int(df['iqr_prix_mad'].sum())}, IForest={int(df['iforest_aberrant'].sum())}, retirés (erreurs)={len(errors)}")

    fig, ax = plt.subplots(figsize=(7, 4.2))
    ok = ~df["iforest_aberrant"]
    ax.scatter(df.loc[ok, "cpu_tier"] + np.random.default_rng(0).uniform(-.15, .15, ok.sum()),
               df.loc[ok, "prix_mad"], s=14, alpha=.6, color=L.PALETTE[0], label="normal")
    ax.scatter(df.loc[~ok, "cpu_tier"], df.loc[~ok, "prix_mad"], s=40, marker="x",
               color=L.PALETTE[7], label="Isolation Forest : atypique")
    ax.set_yscale("log")
    ax.set(title="Les atypiques sont aux deux extrêmes de gamme, pas des erreurs",
           xlabel="Gamme CPU (1 = entrée … 5 = très haut de gamme)", ylabel="Prix (MAD, échelle log)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIG / "fig_aberrants.png")
    plt.close(fig)

    # ---------------- 4.4 bilan avant / après --------------------------------
    df = df.drop(columns=[c for c in df.columns if c.startswith("iqr_")] )
    bilan_df = pd.DataFrame({
        "indicateur": ["lignes", "doublons", "manquants (specs numériques)", "aberrants retirés (erreurs)"],
        "avant": [bilan["lignes"][0], bilan["doublons"][0], bilan["manquants"][0], "-"],
        "apres": [len(df), int(df.duplicated("url").sum()), int(df[to_impute].isna().sum().sum()),
                  bilan["aberrants_traites"][0]],
    })
    bilan_df.to_csv(OUT / "bilan_nettoyage.csv", index=False)
    print("\n", bilan_df.to_string(index=False))
    CLEAN.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(CLEAN, index=False)
    print(f"\nFichier propre : {CLEAN} ({df.shape[0]} x {df.shape[1]})")


if __name__ == "__main__":
    main()

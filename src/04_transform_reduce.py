# -*- coding: utf-8 -*-
"""
04_transform_reduce.py — Partie 5 : variables créées, transformations,
sélection de variables et ACP normée.

Entrée  : data/clean/laptops_clean.csv
Sorties : data/clean/laptops_features.csv, outputs/echelles.csv,
          outputs/selection.csv, outputs/acp_variance.csv, outputs/acp_correlations.csv,
          outputs/acp_individus_commentes.csv, outputs/reponse_provisoire.txt,
          report/figures/fig7..fig9_*.png
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestRegressor
from sklearn.feature_selection import VarianceThreshold
from sklearn.linear_model import LassoCV
from sklearn.preprocessing import MinMaxScaler, RobustScaler, StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent))
import laptops_lib as L  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT, FIG = ROOT / "outputs", ROOT / "report" / "figures"

# Variables de caractéristiques candidates (après transformation)
SPEC_T = ["cpu_tier", "cpu_generation", "log2_ram", "log2_stockage", "ecran_pouces",
          "pixels_mp", "frequence_hz", "gpu_vram_go", "garantie_mois"]


def build_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Transformations (5.2) + encodages. Chaque choix est justifié en commentaire."""
    X = pd.DataFrame(index=df.index)
    # log : RAM et stockage doublent par paliers (8, 16, 32 Go) -> log2 rend
    # les écarts réguliers ; le prix est asymétrique -> log
    X["log2_ram"] = np.log2(df["ram_go"])
    X["log2_stockage"] = np.log2(df["stockage_go"])
    for c in ["cpu_tier", "cpu_generation", "ecran_pouces", "pixels_mp", "frequence_hz",
              "gpu_vram_go", "garantie_mois"]:
        X[c] = df[c]  # cpu_tier = encodage ORDINAL (l'ordre des gammes a un sens)
    # one-hot : peu de modalités, pas d'ordre
    X = X.join(pd.get_dummies(df[["categorie", "etat", "os"]], drop_first=True, dtype=float))
    X["gpu_dedie"] = df["gpu_dedie"].eq("Oui").astype(float)
    # fréquence : la marque a beaucoup de modalités -> 1 colonne au lieu de 15
    X["marque_freq"] = df["marque"].map(df["marque"].value_counts(normalize=True))
    return X


def main():
    plt = L.plot_style()
    df = L.add_features(pd.read_csv(ROOT / "data" / "clean" / "laptops_clean.csv"))
    df["log_prix"] = np.log(df["prix_mad"])
    X = build_matrix(df)

    # ---------------- 5.2 comparaison des mises à l'échelle -----------------
    v = df[["prix_mad"]]
    ech = pd.DataFrame({
        "brut": v["prix_mad"].describe(),
        "MinMax": pd.Series(MinMaxScaler().fit_transform(v).ravel()).describe(),
        "Standard": pd.Series(StandardScaler().fit_transform(v).ravel()).describe(),
        "Robuste": pd.Series(RobustScaler().fit_transform(v).ravel()).describe(),
        "Standard(log)": pd.Series(StandardScaler().fit_transform(np.log(v)).ravel()).describe(),
    }).round(2)
    ech.to_csv(OUT / "echelles.csv")
    # Choix : standardisation après log (l'ACP normée l'exige, et le log a déjà
    # neutralisé l'asymétrie ; Min-Max serait écrasé par les quelques PC à 40 000+ MAD)

    # ---------------- 5.3 sélection -----------------------------------------
    vt = VarianceThreshold(1e-3).fit(X)
    constant = X.columns[~vt.get_support()].tolist()
    X = X.loc[:, vt.get_support()]
    corr = X.corr().abs()
    upper = corr.where(np.triu(np.ones(corr.shape, dtype=bool), 1))
    redundant = [c for c in upper.columns if (upper[c] > 0.9).any()]
    X = X.drop(columns=redundant)
    Z = StandardScaler().fit_transform(X)
    y = df["log_prix"]  # cible de la sélection : ce qui explique le prix
    lasso = LassoCV(cv=5, random_state=42).fit(Z, y)
    rf = RandomForestRegressor(n_estimators=400, random_state=42, min_samples_leaf=3).fit(X, y)
    sel = pd.DataFrame({"variable": X.columns, "coef_lasso": lasso.coef_.round(3),
                        "importance_foret": rf.feature_importances_.round(3)})
    sel["retenue"] = (sel["coef_lasso"].abs() > 0.01) & (sel["importance_foret"] > 0.01)
    sel = sel.sort_values("importance_foret", ascending=False)
    sel.to_csv(OUT / "selection.csv", index=False)
    print(f"Constantes écartées : {constant} ; redondantes (|r| > 0,9) : {redundant}")
    print(f"R² Lasso (log prix) : {lasso.score(Z, y):.2f}")
    print(sel.to_string(index=False))

    # ---------------- 5.4 ACP normée ------------------------------------------
    A = pd.concat([X[[c for c in SPEC_T if c in X.columns]], df[["log_prix"]]], axis=1)
    sc = StandardScaler().fit(A)
    Za = sc.transform(A)
    pca = PCA().fit(Za)
    eig = pca.explained_variance_
    var = pd.DataFrame({"axe": [f"F{i+1}" for i in range(len(eig))], "valeur_propre": eig.round(3),
                        "variance_%": (100 * pca.explained_variance_ratio_).round(1),
                        "cumul_%": (100 * pca.explained_variance_ratio_.cumsum()).round(1)})
    var.to_csv(OUT / "acp_variance.csv", index=False)
    # Nombre d'axes : critère de Kaiser (valeur propre > 1) borné par 70 % de cumul
    k = max(2, int((eig > 1).sum()))
    print(f"\nACP : {k} axes retenus (Kaiser), cumul = {var['cumul_%'][k-1]} %")
    coords = pca.transform(Za)
    loadings = pca.components_.T * np.sqrt(eig)  # corrélations variables-axes
    corr_df = pd.DataFrame(loadings[:, :k], index=A.columns, columns=[f"F{i+1}" for i in range(k)]).round(3)
    corr_df.to_csv(OUT / "acp_correlations.csv")
    print(corr_df.to_string())
    d2 = (Za ** 2).sum(axis=1)
    cos2 = coords[:, :2] ** 2 / d2[:, None]
    for i in range(k):
        df[f"F{i+1}"] = coords[:, i]
    df["cos2_plan12"] = cos2.sum(axis=1)

    # Individus commentés : les 5 extrêmes de F1 et F2, avec leur cos² (qualité)
    idx = pd.Index(np.r_[np.argsort(coords[:, 0])[[0, 1, -2, -1]], np.argsort(coords[:, 1])[[0, -1]]]).unique()
    com = df.loc[idx, ["nom", "prix_mad", "F1", "F2", "cos2_plan12"]].round(3)
    com["bien_represente"] = com["cos2_plan12"] >= 0.5
    com.to_csv(OUT / "acp_individus_commentes.csv", index=False)

    # Figures : éboulis, plan des individus, cercle des corrélations
    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    ax.bar(var["axe"], var["variance_%"], color=L.PALETTE[0])
    ax.plot(var["axe"], var["cumul_%"], marker="o", color=L.PALETTE[1], label="cumul")
    ax.axhline(100 / len(eig), ls=":", color="#666", label="seuil de Kaiser (moyenne)")
    ax.set(title=f"{k} axes résument {var['cumul_%'][k-1]:.0f} % de l'information",
           xlabel="Axe", ylabel="Variance expliquée (%)", ylim=(0, 100))
    ax.legend()
    fig.tight_layout(); fig.savefig(FIG / "fig7_acp_eboulis.png"); plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.5, 5))
    for i, (cat, g) in enumerate(df.groupby("categorie")):
        ax.scatter(g["F1"], g["F2"], s=14, alpha=.6, label=cat, color=L.PALETTE[i])
    for _, r in com[com["bien_represente"]].iterrows():
        ax.annotate(str(r["nom"])[:24], (r["F1"], r["F2"]), fontsize=7, xytext=(4, 4), textcoords="offset points")
    ax.axhline(0, color="#999", lw=.8); ax.axvline(0, color="#999", lw=.8)
    ax.set(title="Plan F1 x F2 : les gamers à droite, les petits budgets à gauche",
           xlabel=f"F1 ({var['variance_%'][0]} %)", ylabel=f"F2 ({var['variance_%'][1]} %)")
    ax.legend()
    fig.tight_layout(); fig.savefig(FIG / "fig8_acp_individus.png"); plt.close(fig)

    fig, ax = plt.subplots(figsize=(5.8, 5.8))
    ax.add_patch(plt.Circle((0, 0), 1, fill=False, color="#666"))
    for k_, (name, (a, b)) in enumerate(zip(A.columns, loadings[:, :2])):
        ax.arrow(0, 0, a, b, head_width=.03, color=L.PALETTE[7] if name == "log_prix" else L.PALETTE[0], length_includes_head=True)
        # décalage alterné : évite que deux flèches proches superposent leurs noms
        ax.text(a * 1.05, b * 1.05 + (0.05 if k_ % 2 else -0.05), name, fontsize=8, ha="left" if a > 0 else "right")
    ax.axhline(0, color="#999", lw=.8); ax.axvline(0, color="#999", lw=.8)
    ax.set(xlim=(-1.1, 1.1), ylim=(-1.1, 1.1), aspect="equal",
           title="F1 = puissance et prix ; F2 oppose RAM/définition à écran/garantie",
           xlabel=f"F1 ({var['variance_%'][0]} %)", ylabel=f"F2 ({var['variance_%'][1]} %)")
    fig.tight_layout(); fig.savefig(FIG / "fig9_acp_cercle.png"); plt.close(fig)

    # ---------------- 5.5 réponse provisoire --------------------------------
    lines = ["Meilleur rapport score/prix par classe de budget (réponse provisoire) :"]
    for cl, g in df.groupby("classe_budget", observed=True):
        b = g.nlargest(1, "rapport_score_prix").iloc[0]
        lines.append(f"- {cl} MAD : {b['nom']} — {b['prix_mad']:,.0f} MAD, score {b['score_performance']:.0f}/100, "
                     f"{b['rapport_score_prix']:.2f} pts / 1000 MAD ({b['etat']})")
    med = df.groupby("classe_budget", observed=True)["rapport_score_prix"].median().round(2)
    lines.append("Rapport médian par classe : " + ", ".join(f"{k} = {v}" for k, v in med.items()))
    (OUT / "reponse_provisoire.txt").write_text("\n".join(lines), encoding="utf-8")
    print("\n" + "\n".join(lines))
    df.to_csv(ROOT / "data" / "clean" / "laptops_features.csv", index=False)


if __name__ == "__main__":
    main()

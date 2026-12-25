# -*- coding: utf-8 -*-
"""
03_explore.py — Partie 3 : exploration et visualisation.

Entrée  : data/clean/laptops_clean.csv
Sorties : outputs/description_variables.csv, outputs/stats_descriptives.csv,
          outputs/constats.txt, report/figures/fig1..fig6_*.png

Règles de lecture appliquées à chaque graphique : le titre énonce le message,
les axes portent les unités, les barres partent de zéro, échelle log pour le
prix (asymétrique), palette lisible par les daltoniens (ordre fixe).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import laptops_lib as L  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT, FIG = ROOT / "outputs", ROOT / "report" / "figures"

DESCRIPTIONS = {
    "nom": "Intitulé commercial du modèle", "url": "Adresse de la fiche (identifiant)",
    "reference": "Référence vendeur", "marque": "Fabricant harmonisé",
    "categorie": "Rayon du site (Gamer / Multimédia / Professionnel)",
    "etat": "Neuf / Occasion / Reconditionné", "disponible": "En stock le jour de la collecte",
    "prix_mad": "Prix TTC affiché (MAD)", "ancien_prix_mad": "Prix barré avant remise (MAD)",
    "cpu_modele": "Libellé du processeur", "cpu_marque": "Fabricant du CPU",
    "cpu_tier": "Gamme CPU ordinale 1 (entrée) à 5 (très haut de gamme)",
    "cpu_generation": "Génération du CPU", "ram_go": "Mémoire vive (Go)",
    "ram_type": "Type de RAM", "stockage_go": "Stockage total (Go)",
    "ecran_pouces": "Diagonale (pouces)", "pixels_mp": "Définition (mégapixels)",
    "frequence_hz": "Fréquence d'affichage (Hz)", "gpu": "Carte graphique",
    "gpu_dedie": "Carte graphique dédiée (Oui/Non)", "gpu_vram_go": "Mémoire vidéo dédiée (Go)",
    "os": "Système livré", "garantie_mois": "Garantie (mois)", "poids_kg": "Poids (kg), rarement publié",
    "autonomie_h": "Autonomie annoncée (h), rarement publiée", "source": "Site source",
    "date_collecte": "Date de collecte", "iforest_score": "Score d'atypicité (Isolation Forest)",
    "iforest_aberrant": "Atypique selon Isolation Forest",
}


def main():
    plt = L.plot_style()
    import seaborn as sns
    df = pd.read_csv(ROOT / "data" / "clean" / "laptops_clean.csv")
    df = L.add_features(df)  # score utilisé par le graphique métier (fig 6)
    OUT.mkdir(exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)

    # ---------------- 3.1 description du jeu --------------------------------
    print(f"Dimensions : {df.shape[0]} lignes x {df.shape[1]} colonnes")
    desc = pd.DataFrame({"variable": df.columns,
                         "type": ["numérique" if pd.api.types.is_numeric_dtype(df[c]) else "catégorielle/texte" for c in df.columns],
                         "signification": [DESCRIPTIONS.get(c, "Variable créée (Partie 5)") for c in df.columns],
                         "n_valeurs_distinctes": [df[c].nunique() for c in df.columns],
                         "taux_manquants_%": (df.isna().mean() * 100).round(1).values})
    desc.to_csv(OUT / "description_variables.csv", index=False)
    num = df[L.NUM_COLS].describe().T.round(1)
    num["asymetrie"] = df[L.NUM_COLS].skew().round(2)
    num.to_csv(OUT / "stats_descriptives.csv")
    print(num.to_string())
    for c in ["marque", "etat", "categorie"]:
        print(f"\n{c} :\n{df[c].value_counts().head(10).to_string()}")

    # ---------------- 3.2 graphiques -----------------------------------------
    # Fig 1 — Distribution : à quoi ressemble la distribution des prix ?
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
    ax[0].hist(df["prix_mad"], bins=30, color=L.PALETTE[0], edgecolor="white")
    ax[0].set(title=f"Prix très asymétrique (asymétrie = {df['prix_mad'].skew():.1f})",
              xlabel="Prix (MAD)", ylabel="Nombre de laptops")
    ax[1].hist(np.log10(df["prix_mad"]), bins=30, color=L.PALETTE[0], edgecolor="white")
    ax[1].set(title="En log, la distribution devient presque symétrique",
              xlabel="log10(prix en MAD)", ylabel="Nombre de laptops")
    fig.tight_layout(); fig.savefig(FIG / "fig1_distribution_prix.png"); plt.close(fig)

    # Fig 2 — Comparaison de groupes : les marques ont-elles des prix différents ?
    top = df["marque"].value_counts().index[:8]
    sub = df[df["marque"].isin(top)]
    order = sub.groupby("marque")["prix_mad"].median().sort_values().index
    fig, ax = plt.subplots(figsize=(9, 4.2))
    sns.boxplot(data=sub, x="marque", y="prix_mad", order=order, color=L.PALETTE[0],
                ax=ax, fliersize=2, boxprops={"alpha": .7})
    ax.set_yscale("log")
    ax.set(title="Le prix médian varie fortement d'une marque à l'autre",
           xlabel="Marque (8 plus représentées)", ylabel="Prix (MAD, échelle log)")
    fig.tight_layout(); fig.savefig(FIG / "fig2_prix_par_marque.png"); plt.close(fig)

    # Fig 3 — Relation entre deux variables : RAM et prix
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for i, (e, g) in enumerate(df.groupby("etat")):
        ax.scatter(g["ram_go"] * np.random.default_rng(i).uniform(.93, 1.07, len(g)), g["prix_mad"],
                   s=16, alpha=.6, label=e, color=L.PALETTE[i])
    ax.set_xscale("log", base=2); ax.set_yscale("log")
    ax.set_xticks([4, 8, 16, 32, 64]); ax.set_xticklabels([4, 8, 16, 32, 64])
    rho = stats.spearmanr(df["ram_go"], df["prix_mad"]).statistic
    ax.set(title=f"Plus de RAM, prix plus élevé (Spearman ρ = {rho:.2f})",
           xlabel="RAM (Go, échelle log2)", ylabel="Prix (MAD, échelle log)")
    ax.legend(title="État")
    fig.tight_layout(); fig.savefig(FIG / "fig3_ram_vs_prix.png"); plt.close(fig)

    # Fig 4 — Matrice de corrélation (Spearman : robuste à l'asymétrie)
    cols = L.NUM_COLS
    corr = df[cols].corr(method="spearman")
    fig, ax = plt.subplots(figsize=(7.5, 6))
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="RdBu_r", vmin=-1, vmax=1, center=0,
                square=True, cbar_kws={"label": "ρ de Spearman"}, ax=ax, annot_kws={"size": 7})
    top3 = corr["prix_mad"].drop("prix_mad").sort_values(ascending=False).index[:3]
    ax.set_title(f"Le prix suit d'abord {', '.join(top3)}")
    fig.tight_layout(); fig.savefig(FIG / "fig4_correlations.png"); plt.close(fig)

    # Fig 5 — Comparaison de groupes : remise et état
    g = df.groupby("etat")["prix_mad"].median().sort_values()
    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    ax.barh(g.index, g.values, color=L.PALETTE[0])
    ax.set_xlim(0, None)  # barres qui partent de zéro
    for y, v in enumerate(g.values):
        ax.text(v, y, f" {v:,.0f}".replace(",", " "), va="center")
    ax.set(title="Occasion et reconditionné : prix médian bien plus bas que le neuf",
           xlabel="Prix médian (MAD)", ylabel="")
    fig.tight_layout(); fig.savefig(FIG / "fig5_prix_par_etat.png"); plt.close(fig)

    # Fig 6 — Question métier : score de performance vs prix, frontière d'efficacité
    d = df.sort_values("prix_mad")
    frontier = d[d["score_performance"] >= d["score_performance"].cummax()]
    fig, ax = plt.subplots(figsize=(8, 4.6))
    for i, (cat, g) in enumerate(df.groupby("categorie")):
        ax.scatter(g["prix_mad"], g["score_performance"], s=16, alpha=.55, label=cat, color=L.PALETTE[i])
    ax.step(frontier["prix_mad"], frontier["score_performance"], where="post", color="#191919",
            lw=1.5, label="Frontière : meilleur score à ce prix")
    best = df.nlargest(3, "rapport_score_prix")
    for _, r in best.iterrows():
        ax.annotate(str(r["nom"])[:28], (r["prix_mad"], r["score_performance"]), fontsize=7,
                    xytext=(5, 5), textcoords="offset points")
    ax.set_xscale("log")
    ax.set(title="Les meilleurs rapports sont sur la frontière, dans la tranche basse-moyenne",
           xlabel="Prix (MAD, échelle log)", ylabel="Score de performance (0-100)")
    ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(FIG / "fig6_score_vs_prix.png"); plt.close(fig)

    # ---------------- 3.4 trois constats (chiffrés automatiquement) ----------
    med_etat = df.groupby("etat")["rapport_score_prix"].median()
    corr_p = corr["prix_mad"].drop("prix_mad").sort_values(ascending=False)
    constats = [
        f"1. Le prix est {'très' if df['prix_mad'].skew() > 1 else 'modérément'} asymétrique à droite "
        f"(asymétrie {df['prix_mad'].skew():.2f}, médiane {df['prix_mad'].median():,.0f} MAD, "
        f"max {df['prix_mad'].max():,.0f} MAD) : on travaillera en log(prix).",
        f"2. Les variables les plus liées au prix sont {', '.join(corr_p.index[:3])} "
        f"(ρ = {', '.join(f'{v:.2f}' for v in corr_p.values[:3])}) : plusieurs specs sont corrélées entre elles, "
        f"d'où l'intérêt d'une ACP et d'une sélection.",
        "3. Rapport score/prix médian par état : " + ", ".join(f"{k} = {v:.2f}" for k, v in med_etat.items())
        + " : l'état doit rester un filtre de la simulation.",
    ]
    (OUT / "constats.txt").write_text("\n".join(constats), encoding="utf-8")
    print("\n" + "\n".join(constats))


if __name__ == "__main__":
    main()

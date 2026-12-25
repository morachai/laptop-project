# -*- coding: utf-8 -*-
"""
05_model_bonus.py — Bonus : modèle d'apprentissage automatique.

Cible (B.1) : « bonne affaire » = 1 si le prix réel est INFÉRIEUR au prix
attendu pour ses caractéristiques techniques. Le prix attendu vient d'une
régression hédonique log(prix) ~ specs, ajustée sur l'apprentissage SEUL.

Variables retirées car elles donnent directement la réponse : prix, ancien
prix, remise, score_performance, rapport_score_prix, prix_par_go_ram.
Question posée au modèle : sans voir le prix, peut-on dire, à partir de la
marque, de l'état, du rayon, de la garantie et des specs, si une offre sera
une bonne affaire ? (lien direct avec les hypothèses H2 et H3)

Sorties : outputs/ml_resultats.csv, outputs/ml_matrice_confusion.csv,
          report/figures/fig10_ml_comparaison.png, models/model_bundle.joblib
"""
from __future__ import annotations

import sys
from functools import partial  # (une lambda ne se sauvegarde pas avec joblib)
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.dummy import DummyClassifier
from sklearn.feature_selection import SelectKBest, mutual_info_classif
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

sys.path.insert(0, str(Path(__file__).resolve().parent))
import laptops_lib as L  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT, FIG, MOD = ROOT / "outputs", ROOT / "report" / "figures", ROOT / "models"

HEDONIC = ["cpu_tier", "cpu_generation", "ram_go", "stockage_go", "gpu_vram_go",
           "pixels_mp", "ecran_pouces"]
NUM = HEDONIC + ["frequence_hz", "garantie_mois"]
CAT = ["marque", "etat", "categorie", "os", "cpu_marque"]
SEED = 42


def hedonic_X(df: pd.DataFrame) -> pd.DataFrame:
    X = df[HEDONIC].copy()
    X["ram_go"], X["stockage_go"] = np.log2(X["ram_go"]), np.log2(X["stockage_go"])
    return X


def preprocessor() -> ColumnTransformer:
    # Imputation, mise à l'échelle et encodage DANS le pipeline : ajustés sur
    # l'apprentissage seulement (y compris dans chaque pli de validation croisée)
    return ColumnTransformer([
        ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), NUM),
        ("cat", Pipeline([("imp", SimpleImputer(strategy="most_frequent")),
                          ("oh", OneHotEncoder(handle_unknown="ignore", min_frequency=5))]), CAT),
    ])


def make(model, version: str) -> Pipeline:
    steps = [("prep", preprocessor())]
    if version == "selection":
        steps.append(("sel", SelectKBest(partial(mutual_info_classif, random_state=SEED), k=8)))
    elif version == "acp":
        steps.append(("pca", PCA(n_components=5, random_state=SEED)))
    steps.append(("clf", clone(model)))  # copie neuve : un modèle par version
    return Pipeline(steps)


def main():
    plt = L.plot_style()
    OUT.mkdir(exist_ok=True); MOD.mkdir(exist_ok=True)
    df = pd.read_csv(ROOT / "data" / "clean" / "laptops_clean.csv")
    df = df.dropna(subset=HEDONIC + ["prix_mad"]).reset_index(drop=True)

    # B.2 : séparation AVANT tout ajustement. La cible n'existe qu'après la
    # régression hédonique (ajustée sur le train) : on stratifie donc sur le
    # croisement rayon x état, qui structure fortement les prix.
    strat = df["categorie"] + "_" + df["etat"]
    # Strates trop petites (< 5 lignes) regroupées ; si ce groupe a encore moins
    # de 2 lignes, il rejoint la strate la plus fréquente (sinon split impossible).
    strat = strat.where(strat.map(strat.value_counts()) >= 5, "autre")
    if (strat == "autre").sum() < 2:
        strat = strat.replace("autre", strat.value_counts().index[0])
    tr, te = train_test_split(df.index, test_size=0.2, stratify=strat, random_state=SEED)
    hed = LinearRegression().fit(hedonic_X(df.loc[tr]), np.log(df.loc[tr, "prix_mad"]))
    df["prix_attendu"] = np.exp(hed.predict(hedonic_X(df)))
    df["bonne_affaire"] = (df["prix_mad"] < df["prix_attendu"]).astype(int)
    Xtr, Xte = df.loc[tr, NUM + CAT], df.loc[te, NUM + CAT]
    ytr, yte = df.loc[tr, "bonne_affaire"], df.loc[te, "bonne_affaire"]
    print(f"Train {len(tr)} / test {len(te)} — part de « bonnes affaires » : "
          f"train {ytr.mean():.0%}, test {yte.mean():.0%} ; R² hédonique (train) "
          f"{hed.score(hedonic_X(df.loc[tr]), np.log(df.loc[tr, 'prix_mad'])):.2f}")

    models = {
        "Référence (classe majoritaire)": DummyClassifier(strategy="most_frequent"),
        "Régression logistique": LogisticRegression(max_iter=2000, class_weight="balanced"),
        "Arbre de décision (prof. 4)": DecisionTreeClassifier(max_depth=4, class_weight="balanced", random_state=SEED),
        "KNN (k = 7)": KNeighborsClassifier(n_neighbors=7),
    }
    # F1 MACRO (moyenne des F1 des deux classes) : le F1 de la seule classe 1
    # avantage à tort la référence qui prédit toujours 1 (rappel = 100 %).
    cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
    res, fitted = [], {}
    for version in ["toutes", "selection", "acp"]:
        for name, m in models.items():
            pipe = make(m, version)
            f1_cv = cross_val_score(pipe, Xtr, ytr, cv=cv, scoring="f1_macro").mean()
            pipe.fit(Xtr, ytr)
            p = pipe.predict(Xte)
            res.append({"version": version, "modele": name, "F1macro_cv5_train": round(f1_cv, 3),
                        "precision_test": round(precision_score(yte, p, zero_division=0), 3),
                        "rappel_test": round(recall_score(yte, p, zero_division=0), 3),
                        "F1_classe1_test": round(f1_score(yte, p, zero_division=0), 3),
                        "F1macro_test": round(f1_score(yte, p, average="macro", zero_division=0), 3),
                        "exactitude_test": round((p == yte).mean(), 3)})
            fitted[(version, name)] = pipe
    res = pd.DataFrame(res)
    res.to_csv(OUT / "ml_resultats.csv", index=False)
    print(res.to_string(index=False))

    # Meilleur modèle choisi sur la validation croisée (jamais sur le test)
    best = res[~res["modele"].str.startswith("Référence")].sort_values("F1macro_cv5_train").iloc[-1]
    pipe = fitted[(best["version"], best["modele"])]
    cm = confusion_matrix(yte, pipe.predict(Xte))
    pd.DataFrame(cm, index=["réel 0", "réel 1"], columns=["prédit 0", "prédit 1"]).to_csv(OUT / "ml_matrice_confusion.csv")
    print(f"\nMeilleur (F1 CV) : {best['modele']} / {best['version']}\nMatrice de confusion (test) :\n{cm}")

    fig, ax = plt.subplots(figsize=(8.5, 4))
    piv = res.pivot(index="modele", columns="version", values="F1macro_cv5_train")[["toutes", "selection", "acp"]]
    piv.plot.barh(ax=ax, color=L.PALETTE[:3], width=.75)
    ax.set_xlim(0, 1)
    ax.set(title="F1 macro en validation croisée, par modèle et version des données",
           xlabel="F1 macro moyen (5 plis, apprentissage)", ylabel="")
    ax.legend(title="Données", loc="lower right")
    fig.tight_layout(); fig.savefig(FIG / "fig10_ml_comparaison.png"); plt.close(fig)

    joblib.dump({"hedonic": hed, "hedonic_cols": HEDONIC, "classifier": pipe, "num": NUM, "cat": CAT,
                 "best": best.to_dict(), "choices": {c: sorted(df[c].dropna().unique().tolist()) for c in CAT}},
                MOD / "model_bundle.joblib")
    print(f"Modèle enregistré : {MOD / 'model_bundle.joblib'}")


if __name__ == "__main__":
    main()

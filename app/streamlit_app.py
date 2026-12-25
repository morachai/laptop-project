# -*- coding: utf-8 -*-
"""
Application d'aide à la décision : « Quel PC portable offre le meilleur
rapport prix / caractéristiques ? »

Lancement : streamlit run app/streamlit_app.py
Pages : Données, Exploration, Préparation, Réduction (ACP), Simulation, Prédiction (bonus).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scipy.stats.mstats import winsorize
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.impute import KNNImputer
from sklearn.preprocessing import MinMaxScaler, RobustScaler, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import laptops_lib as L  # noqa: E402

st.set_page_config(page_title="Quel PC portable acheter ?", page_icon="💻", layout="wide")
PAL = L.PALETTE
REQUIRED = ["nom", "prix_mad", "marque", "etat", "categorie", "cpu_tier", "ram_go", "stockage_go"]
CLEAN_PATH = ROOT / "data" / "clean" / "laptops_clean.csv"
RAW_DIR = ROOT / "data" / "raw"


# ----------------------------------------------------------------------------
# Chargement (avec gestion d'erreurs : message au lieu d'un plantage)
# ----------------------------------------------------------------------------
@st.cache_data
def load_csv(path_or_buffer) -> pd.DataFrame:
    return pd.read_csv(path_or_buffer)


def to_analysis_table(df: pd.DataFrame) -> pd.DataFrame:
    """Un CSV brut (sortie du scraper) est converti ; un CSV propre est gardé."""
    if "prix_mad" not in df.columns and "prix" in df.columns:
        df = L.parse_raw(df)
        df = df[df["prix_mad"].notna()]
        for c in L.NUM_COLS:
            if c in df and df[c].isna().any():
                df[c] = df[c].fillna(df[c].median())
    return df


def get_data() -> tuple[pd.DataFrame | None, str]:
    st.sidebar.markdown("### Source des données")
    choice = st.sidebar.radio("Jeu de données", ["Jeu collecté (propre)", "Importer un CSV"], label_visibility="collapsed")
    try:
        if choice == "Importer un CSV":
            up = st.sidebar.file_uploader("Fichier CSV", type="csv")
            if up is None:
                st.info("Importez un fichier CSV (brut du scraper ou déjà nettoyé) dans la barre latérale.")
                return None, ""
            df, label = load_csv(up), f"Fichier importé : {up.name}"
        else:
            if not CLEAN_PATH.exists():
                st.error("data/clean/laptops_clean.csv est introuvable : lancez d'abord src/01_scrape.py puis src/02_clean.py.")
                return None, ""
            df = load_csv(CLEAN_PATH)
            label = f"Ultrapc.ma — collecte du {df['date_collecte'].dropna().iloc[0] if 'date_collecte' in df and df['date_collecte'].notna().any() else '?'}"
        df = to_analysis_table(df)
    except (pd.errors.ParserError, UnicodeDecodeError, ValueError) as e:
        st.error(f"Fichier illisible : {e}. Vérifiez qu'il s'agit bien d'un CSV séparé par des virgules, encodé en UTF-8.")
        return None, ""
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        st.error(f"Colonnes absentes : {', '.join(missing)}. Le fichier doit venir de 01_scrape.py ou 02_clean.py.")
        return None, ""
    if df.empty:
        st.error("Le fichier ne contient aucune ligne exploitable (aucun prix lisible).")
        return None, ""
    return L.add_features(df.reset_index(drop=True)), label


def filters(df: pd.DataFrame, key: str) -> pd.DataFrame:
    """Filtres communs (barre latérale). Renvoie le sous-ensemble filtré."""
    st.sidebar.markdown("### Filtres")
    brands = st.sidebar.multiselect("Marque", sorted(df["marque"].dropna().unique()), key=f"m{key}")
    etats = st.sidebar.multiselect("État", sorted(df["etat"].dropna().unique()), key=f"e{key}")
    cats = st.sidebar.multiselect("Rayon", sorted(df["categorie"].dropna().unique()), key=f"c{key}")
    lo, hi = int(df["prix_mad"].min()), int(df["prix_mad"].max())
    pr = st.sidebar.slider("Prix (MAD)", lo, hi, (lo, hi), step=100, key=f"p{key}")
    out = df[df["prix_mad"].between(*pr)]
    if brands:
        out = out[out["marque"].isin(brands)]
    if etats:
        out = out[out["etat"].isin(etats)]
    if cats:
        out = out[out["categorie"].isin(cats)]
    return out


def in_stock(d: pd.DataFrame) -> pd.Series:
    """Relu depuis un CSV, « disponible » peut valoir True ou le texte "True"."""
    return d["disponible"].astype(str).str.lower().eq("true")


def mad(x) -> str:
    """12 999 MAD (espace comme séparateur de milliers, à la française)."""
    return f"{x:,.0f} MAD".replace(",", "\u202f")


def no_result(d: pd.DataFrame, n: int = 1) -> bool:
    if len(d) < n:
        st.warning("Aucun laptop ne correspond à ces filtres. Élargissez la plage de prix ou retirez un filtre.")
        return True
    return False


# ----------------------------------------------------------------------------
# Pages
# ----------------------------------------------------------------------------
def page_donnees(df, label):
    st.header("1. Données")
    c1, c2, c3 = st.columns(3)
    c1.metric("Lignes (modèles)", df.shape[0])
    c2.metric("Colonnes", df.shape[1])
    c3.metric("Marques", df["marque"].nunique())
    st.subheader("Premières lignes")
    st.dataframe(df.head(20), width="stretch")
    st.subheader("Valeurs manquantes par colonne")
    raws = sorted(RAW_DIR.glob("laptops_raw_*.csv"))
    show = st.radio("Calculer sur", ["le jeu affiché", "le fichier brut daté (avant nettoyage)"], horizontal=True)
    base = df
    if show.startswith("le fichier brut"):
        if not raws:
            st.warning("Aucun fichier brut dans data/raw/.")
        else:
            base = L.parse_raw(load_csv(raws[-1]))
            st.caption(f"Fichier : {raws[-1].name} (parsé, avant imputation)")
    miss = base.isna().sum().rename("manquants").to_frame()
    miss["%"] = (100 * miss["manquants"] / len(base)).round(1)
    miss = miss[miss["manquants"] > 0].sort_values("%", ascending=True)
    if miss.empty:
        st.success("Aucune valeur manquante.")
    else:
        fig = px.bar(miss, x="%", orientation="h", color_discrete_sequence=[PAL[0]],
                     title="Part de valeurs manquantes par variable", labels={"index": "", "%": "% manquant"})
        fig.update_xaxes(range=[0, 100])
        st.plotly_chart(fig, width="stretch")


def page_exploration(df):
    st.header("2. Exploration")
    d = filters(df, "x")
    st.caption(f"{len(d)} laptops après filtres")
    if no_result(d, 3):
        return
    c1, c2 = st.columns(2)
    log = c1.checkbox("Prix en échelle log", value=True)
    # log_x de plotly ne recalcule pas les classes : on trace log10(prix) directement
    h = d.assign(log10_prix=np.log10(d["prix_mad"]))
    f = px.histogram(h, x="log10_prix" if log else "prix_mad", nbins=30, color_discrete_sequence=[PAL[0]],
                     title="Distribution des prix",
                     labels={"prix_mad": "Prix (MAD)", "log10_prix": "log10(prix en MAD)"})
    f.update_yaxes(title="Nombre de laptops")
    c1.plotly_chart(f, width="stretch")
    top = d["marque"].value_counts().index[:8]
    f = px.box(d[d["marque"].isin(top)], x="marque", y="prix_mad", log_y=True, color_discrete_sequence=[PAL[0]],
               title="Prix par marque (8 plus représentées)", labels={"prix_mad": "Prix (MAD, log)", "marque": ""})
    c2.plotly_chart(f, width="stretch")
    c3, c4 = st.columns(2)
    f = px.scatter(d, x="ram_go", y="prix_mad", color="etat", log_x=True, log_y=True, hover_name="nom",
                   color_discrete_sequence=PAL, title="RAM et prix",
                   labels={"ram_go": "RAM (Go, log)", "prix_mad": "Prix (MAD, log)", "etat": "État"})
    c3.plotly_chart(f, width="stretch")
    corr = d[L.NUM_COLS].corr(method="spearman").round(2)
    f = px.imshow(corr, text_auto=True, color_continuous_scale="RdBu_r", zmin=-1, zmax=1,
                  title="Corrélations (Spearman)")
    c4.plotly_chart(f, width="stretch")
    f = px.scatter(d, x="prix_mad", y="score_performance", color="categorie", hover_name="nom", log_x=True,
                   color_discrete_sequence=PAL, title="Score de performance selon le prix (question métier)",
                   labels={"prix_mad": "Prix (MAD, log)", "score_performance": "Score (0-100)", "categorie": "Rayon"})
    st.plotly_chart(f, width="stretch")


def page_preparation(df):
    st.header("3. Préparation")
    raws = sorted(RAW_DIR.glob("laptops_raw_*.csv"))
    base = L.parse_raw(load_csv(raws[-1])) if raws else df.copy()
    base = base[base["prix_mad"].notna()].drop_duplicates("url").reset_index(drop=True)
    st.caption("Point de départ : le fichier brut daté, parsé (formats corrigés) mais pas encore imputé."
               if raws else "Pas de fichier brut : départ du jeu chargé.")
    cols = [c for c in L.NUM_COLS if c in base]
    c1, c2, c3 = st.columns(3)
    m_na = c1.selectbox("Valeurs manquantes", ["kNN (k = 5)", "Médiane", "Suppression des lignes"])
    m_out = c2.selectbox("Valeurs aberrantes", ["Conserver", "Écrêter (winsorisation 5 %-95 %)",
                                                  "Supprimer (Isolation Forest, 5 %)"])
    m_sc = c3.selectbox("Mise à l'échelle", ["Aucune", "Standardisation", "Min-Max", "Robuste"])
    after = base.copy()
    if m_na.startswith("Suppression"):
        after = after.dropna(subset=cols)
    elif m_na == "Médiane":
        after[cols] = after[cols].fillna(after[cols].median())
    else:
        sc = StandardScaler().fit(after[cols])
        after[cols] = sc.inverse_transform(KNNImputer(n_neighbors=5).fit_transform(sc.transform(after[cols])))
    if no_result(after, 10):
        return
    if m_out.startswith("Écrêter"):
        for c in cols:
            after[c] = np.asarray(winsorize(after[c].to_numpy(), limits=(.05, .05)))
    elif m_out.startswith("Supprimer"):
        Z = StandardScaler().fit_transform(np.log1p(after[cols]))
        after = after[IsolationForest(contamination=.05, random_state=42).fit_predict(Z) == 1]
    scaler = {"Standardisation": StandardScaler(), "Min-Max": MinMaxScaler(), "Robuste": RobustScaler()}.get(m_sc)
    scaled = after.copy()
    if scaler is not None:
        scaled[cols] = scaler.fit_transform(after[cols])
    # Par défaut : la variable la plus manquante, pour que l'effet soit visible
    default = base[cols].isna().sum().idxmax()
    var = st.selectbox("Variable à comparer", cols, index=cols.index(default))
    a, b = st.columns(2)
    a.plotly_chart(px.histogram(base, x=var, nbins=30, title=f"Avant : {var}", color_discrete_sequence=[PAL[0]]),
                   width="stretch")
    b.plotly_chart(px.histogram(scaled, x=var, nbins=30, title=f"Après : {var}", color_discrete_sequence=[PAL[1]]),
                   width="stretch")
    comp = pd.DataFrame({"avant": base[var].describe(), "après": scaled[var].describe()}).round(2)
    comp.loc["manquants"] = [base[var].isna().sum(), scaled[var].isna().sum()]
    st.dataframe(comp.T, width="stretch")
    st.caption(f"Lignes : {len(base)} avant → {len(scaled)} après.")
    st.download_button("Exporter les données préparées en CSV", scaled.to_csv(index=False).encode("utf-8"),
                       "laptops_prepares.csv", "text/csv")


def page_acp(df):
    st.header("4. Réduction (ACP normée)")
    d = df.copy()
    d["log2_ram"], d["log2_stockage"], d["log_prix"] = np.log2(d["ram_go"]), np.log2(d["stockage_go"]), np.log(d["prix_mad"])
    candidates = ["cpu_tier", "cpu_generation", "log2_ram", "log2_stockage", "ecran_pouces", "pixels_mp",
                  "frequence_hz", "gpu_vram_go", "garantie_mois", "log_prix"]
    candidates = [c for c in candidates if c in d]
    vars_ = st.multiselect("Variables de l'ACP", candidates, default=candidates)
    if len(vars_) < 3:
        st.warning("Choisissez au moins 3 variables.")
        return
    A = d[vars_].dropna()
    vars_ = [c for c in vars_ if A[c].std() > 0]  # une variable constante casserait l'ACP
    Z = StandardScaler().fit_transform(A[vars_])
    pca = PCA().fit(Z)
    coords = pca.transform(Z)
    ev = pd.DataFrame({"axe": [f"F{i+1}" for i in range(len(vars_))],
                       "variance %": 100 * pca.explained_variance_ratio_})
    ev["cumul %"] = ev["variance %"].cumsum()
    f = px.bar(ev, x="axe", y="variance %", title="Variance expliquée par axe", color_discrete_sequence=[PAL[0]])
    f.add_scatter(x=ev["axe"], y=ev["cumul %"], mode="lines+markers", name="cumul", line_color=PAL[1])
    f.update_yaxes(range=[0, 100])
    st.plotly_chart(f, width="stretch")
    axes = ev["axe"].tolist()
    c1, c2 = st.columns(2)
    ax_x = c1.selectbox("Axe horizontal", axes, index=0)
    ax_y = c2.selectbox("Axe vertical", axes, index=1)
    i, j = axes.index(ax_x), axes.index(ax_y)
    P = pd.DataFrame({ax_x: coords[:, i], ax_y: coords[:, j]}, index=A.index).join(d[["nom", "categorie", "prix_mad"]])
    c3, c4 = st.columns(2)
    c3.plotly_chart(px.scatter(P, x=ax_x, y=ax_y, color="categorie", hover_name="nom", color_discrete_sequence=PAL,
                               title=f"Individus sur le plan {ax_x} × {ax_y}"), width="stretch")
    load = pca.components_.T * np.sqrt(pca.explained_variance_)
    f = go.Figure()
    t = np.linspace(0, 2 * np.pi, 200)
    f.add_scatter(x=np.cos(t), y=np.sin(t), mode="lines", line_color="#999", showlegend=False)
    for k, v in enumerate(vars_):
        f.add_scatter(x=[0, load[k, i]], y=[0, load[k, j]], mode="lines+text", text=["", v],
                      textposition="top center", line_color=PAL[7] if v == "log_prix" else PAL[0], showlegend=False)
    f.update_layout(title="Cercle des corrélations", xaxis_title=ax_x, yaxis_title=ax_y, width=480, height=480)
    f.update_xaxes(range=[-1.1, 1.1]); f.update_yaxes(range=[-1.1, 1.1], scaleanchor="x")
    c4.plotly_chart(f)


def page_simulation(df, label):
    st.header("5. Quel laptop recommander ?")
    st.sidebar.markdown("### Vos priorités (poids)")
    w = {"prix": st.sidebar.slider("Prix bas", 0, 10, 6), "cpu": st.sidebar.slider("Processeur", 0, 10, 5),
         "ram": st.sidebar.slider("RAM", 0, 10, 4), "stockage": st.sidebar.slider("Stockage", 0, 10, 3),
         "gpu": st.sidebar.slider("Carte graphique (jeu, 3D)", 0, 10, 2),
         "ecran": st.sidebar.slider("Écran", 0, 10, 2)}
    st.sidebar.markdown("### Contraintes")
    budget = st.sidebar.number_input("Budget maximum (MAD)", 1000, 100000, 10000, step=500)
    etats = st.sidebar.multiselect("État accepté", sorted(df["etat"].unique()), default=sorted(df["etat"].unique()))
    ram_min = st.sidebar.select_slider("RAM minimum (Go)", [4, 8, 16, 32, 64], value=8)
    dispo = st.sidebar.checkbox("Seulement les modèles en stock", value=False)
    if sum(w.values()) == 0:
        st.warning("Tous les poids sont à zéro : donnez de l'importance à au moins un critère.")
        return
    d = df.copy()
    d["score_reco"] = L.user_score(d, w)  # normalisé sur TOUT le catalogue : comparable entre filtres
    d = d[(d["prix_mad"] <= budget) & d["etat"].isin(etats) & (d["ram_go"] >= ram_min)]
    if dispo and "disponible" in d:
        d = d[in_stock(d)]
    if no_result(d):
        return
    d = d.sort_values("score_reco", ascending=False)
    best = d.iloc[0]
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Modèles étudiés", f"{len(d)} / {len(df)}")
    k2.metric("Modèle recommandé", str(best["marque"]))
    k3.metric("Score", f"{best['score_reco']:.0f} / 100")
    k4.metric("Prix", mad(best["prix_mad"]))
    top = d.head(10).iloc[::-1]
    f = px.bar(top, x="score_reco", y=top["nom"].str[:55], orientation="h", color_discrete_sequence=[PAL[0]],
               hover_data={"prix_mad": True, "etat": True}, title="Top 10 des laptops pour vos priorités",
               labels={"score_reco": "Score de recommandation (0-100)", "y": ""})
    f.update_xaxes(range=[0, 100])
    st.plotly_chart(f, width="stretch")
    # Critère qui rapporte le plus de points au gagnant (poids x sous-score), pas
    # simplement le plus gros poids : l'explication doit refléter le calcul.
    comp = L.component_scores(df).loc[best.name]
    main_w = max((k for k in w if k != "prix"), key=lambda k: w[k] * comp[k])
    nice = {"cpu": "son processeur", "ram": "sa mémoire vive", "stockage": "son stockage",
            "gpu": "sa carte graphique", "ecran": "son écran"}
    st.success(
        f"**Réponse.** Avec un budget de {mad(budget)} et ces priorités, le meilleur choix est le "
        f"**{best['nom']}** à **{mad(best['prix_mad'])}** ({best['etat'].lower()}) : "
        f"{best['ram_go']:.0f} Go de RAM, {best['stockage_go']:.0f} Go de stockage"
        f"{', carte graphique dédiée' if best['gpu_dedie'] == 'Oui' else ''}. Il arrive en tête surtout grâce à "
        f"{nice[main_w]} (le critère qui lui rapporte le plus de points), pour un prix bas. "
        f"Le 2e choix, {d.iloc[1]['nom'] if len(d) > 1 else '—'}, est une alternative proche."
    )
    n_stock = int(in_stock(d).sum()) if "disponible" in d else 0
    st.info(
        f"**Limites.** Prix relevés sur un seul site ({label}) à une date donnée : ils changent. "
        f"Seuls {n_stock} des {len(d)} modèles retenus sont en stock. Le score est construit à partir de la fiche "
        "technique (gamme et génération du CPU, RAM, stockage, carte graphique, écran) ; il ne mesure ni l'autonomie, "
        "ni le poids, ni la qualité de fabrication, rarement publiés. Certaines specs manquantes ont été estimées (kNN)."
    )
    st.dataframe(d.head(25)[["nom", "prix_mad", "etat", "ram_go", "stockage_go", "cpu_modele", "gpu", "score_reco"]]
                 .round(1), width="stretch")
    st.download_button("Exporter en CSV", d.to_csv(index=False).encode("utf-8"), "recommandations.csv", "text/csv")


def page_prediction(df):
    st.header("6. Prédiction (bonus ML) : est-ce une bonne affaire ?")
    path = ROOT / "models" / "model_bundle.joblib"
    if not path.exists():
        st.warning("Modèle introuvable : lancez d'abord src/05_model_bonus.py.")
        return
    import joblib
    b = joblib.load(path)
    st.caption(f"Classifieur : {b['best']['modele']} (données : {b['best']['version']}), "
               f"F1 macro en validation croisée = {b['best']['F1macro_cv5_train']}.")
    with st.form("pred"):
        c1, c2, c3 = st.columns(3)
        x = {
            "marque": c1.selectbox("Marque", b["choices"]["marque"]),
            "etat": c1.selectbox("État", b["choices"]["etat"]),
            "categorie": c1.selectbox("Rayon", b["choices"]["categorie"]),
            "os": c1.selectbox("Système", b["choices"]["os"]),
            "cpu_marque": c2.selectbox("Marque CPU", b["choices"]["cpu_marque"]),
            "cpu_tier": c2.select_slider("Gamme CPU (1 = Celeron … 5 = i9/Ryzen 9)", [1, 2, 3, 4, 5], 3),
            "cpu_generation": c2.number_input("Génération CPU", 1, 20, 12),
            "ram_go": c2.select_slider("RAM (Go)", [4, 8, 16, 32, 64], 16),
            "stockage_go": c3.select_slider("Stockage (Go)", [128, 256, 512, 1024, 2048], 512),
            "gpu_vram_go": c3.select_slider("VRAM carte dédiée (0 = intégrée)", [0, 4, 6, 8, 12, 16], 0),
            "ecran_pouces": c3.number_input("Écran (pouces)", 11.0, 18.5, 15.6, step=.1),
            "pixels_mp": 2.07, "frequence_hz": c3.select_slider("Fréquence (Hz)", [60, 120, 144, 165, 240], 60),
            "garantie_mois": c1.select_slider("Garantie (mois)", [0, 3, 6, 12, 24], 12),
        }
        prix = st.number_input("Prix proposé (MAD)", 1000, 100000, 8000, step=100)
        ok = st.form_submit_button("Évaluer")
    if not ok:
        return
    X = pd.DataFrame([x])
    H = X[b["hedonic_cols"]].copy()
    H["ram_go"], H["stockage_go"] = np.log2(H["ram_go"]), np.log2(H["stockage_go"])
    attendu = float(np.exp(b["hedonic"].predict(H))[0])
    proba = float(b["classifier"].predict_proba(X[b["num"] + b["cat"]])[0, 1])
    c1, c2, c3 = st.columns(3)
    c1.metric("Prix attendu pour ces specs", mad(attendu))
    c2.metric("Écart du prix proposé", f"{100 * (prix / attendu - 1):+.0f} %")
    c3.metric("Probabilité « bonne affaire » (profil)", f"{proba:.0%}")
    if prix < attendu:
        st.success("Le prix proposé est **inférieur** au prix attendu pour cette configuration : bonne affaire.")
    else:
        st.warning("Le prix proposé est **supérieur** au prix attendu : on paie la marque, l'état ou un autre critère.")
    st.caption("Le prix attendu vient d'une régression log(prix) ~ caractéristiques. La probabilité vient du classifieur, "
               "qui ne voit pas le prix : elle indique si ce type d'offre (marque, état, rayon, specs) tend à être bien placé.")


# ----------------------------------------------------------------------------
def main():
    st.sidebar.title("💻 Aide au choix d'un laptop")
    page = st.sidebar.radio("Navigation", ["Données", "Exploration", "Préparation", "Réduction (ACP)",
                                           "Simulation", "Prédiction (bonus)"])
    df, label = get_data()
    if df is None:
        return
    st.caption(f"Source : {label} · Usage académique, données publiques, aucune donnée personnelle.")
    {"Données": lambda: page_donnees(df, label), "Exploration": lambda: page_exploration(df),
     "Préparation": lambda: page_preparation(df), "Réduction (ACP)": lambda: page_acp(df),
     "Simulation": lambda: page_simulation(df, label), "Prédiction (bonus)": lambda: page_prediction(df)}[page]()


main()

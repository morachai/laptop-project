# -*- coding: utf-8 -*-
"""
Bibliothèque commune du projet « Quel PC portable offre le meilleur rapport
prix / caractéristiques ? ».

Toutes les fonctions de parsing, de nettoyage et de calcul du score sont ici,
pour être partagées par les scripts (src/0x_*.py) ET par l'application
Streamlit : une seule définition = pas d'écart entre rapport et application.
"""
from __future__ import annotations

import re
import unicodedata

import numpy as np
import pandas as pd

# ----------------------------------------------------------------------------
# Constantes
# ----------------------------------------------------------------------------
# Palette catégorielle validée pour les daltoniens (ordre fixe, jamais recyclé)
PALETTE = ["#257de0", "#f47230", "#00b894", "#f2a600",
           "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]

# Valeurs qui signifient « manquant » mais ne sont pas des NaN (manquants cachés)
HIDDEN_NA = {"", "-", "--", "—", "n/a", "na", "nan", "none", "null", "0",
             "non communiqué", "non communique", "nc", "/", "?"}

# Harmonisation des marques écrites de plusieurs façons
BRAND_MAP = {
    "hewlett-packard": "HP", "hewlett packard": "HP", "hp": "HP",
    "asus": "Asus", "asustek": "Asus", "rog": "Asus",
    "lenovo": "Lenovo", "dell": "Dell", "alienware": "Dell",
    "acer": "Acer", "predator": "Acer", "apple": "Apple", "macbook": "Apple",
    "msi": "MSI", "gigabyte": "Gigabyte", "aorus": "Gigabyte",
    "huawei": "Huawei", "microsoft": "Microsoft", "samsung": "Samsung",
    "toshiba": "Toshiba", "dynabook": "Toshiba", "razer": "Razer",
    "lg": "LG", "xiaomi": "Xiaomi", "honor": "Honor", "infinix": "Infinix",
    "chuwi": "Chuwi", "fujitsu": "Fujitsu", "panasonic": "Panasonic",
}
PREMIUM_BRANDS = {"Apple", "Razer", "Microsoft"}

# Colonnes numériques utilisées pour l'analyse (après nettoyage)
NUM_COLS = ["prix_mad", "cpu_tier", "cpu_generation", "ram_go", "stockage_go",
            "ecran_pouces", "pixels_mp", "frequence_hz", "gpu_vram_go",
            "garantie_mois"]
CAT_COLS = ["marque", "categorie", "etat", "cpu_marque", "os", "gpu_dedie"]

# Composantes du score de performance (variable -> poids par défaut)
SCORE_COMPONENTS = {
    "cpu": 0.35, "ram": 0.20, "stockage": 0.15, "gpu": 0.20, "ecran": 0.10,
}


# ----------------------------------------------------------------------------
# Outils texte
# ----------------------------------------------------------------------------
def strip_accents(s: str) -> str:
    """Retire les accents pour comparer « Écran » et « ecran »."""
    return "".join(c for c in unicodedata.normalize("NFKD", s)
                   if not unicodedata.combining(c))


def norm_txt(x) -> str | None:
    """Texte nettoyé (espaces, casse) ou None si manquant / manquant caché."""
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return None
    s = re.sub(r"\s+", " ", str(x).replace("\xa0", " ")).strip()
    return None if s.lower() in HIDDEN_NA else s


def to_number(s) -> float | None:
    """'13 999,00 MAD' -> 13999.0 ; '1.299,50' -> 1299.5 ; None si impossible."""
    s = norm_txt(s)
    if s is None:
        return None
    s = re.sub(r"[^\d,.\s]", "", s).replace(" ", "")
    if not s:
        return None
    # « 1.299,50 » (format FR) ou « 1,299.50 » (format EN)
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


# ----------------------------------------------------------------------------
# Parsing des caractéristiques (unités, notations multiples)
# ----------------------------------------------------------------------------
def parse_ram(s) -> tuple[float | None, str | None]:
    """'16 Go DDR4' -> (16, 'DDR4') ; '8GB' -> (8, None)."""
    s = norm_txt(s)
    if s is None:
        return None, None
    m = re.search(r"(\d{1,3})\s*(?:go|gb|g)\b", s, re.I)
    typ = re.search(r"(LPDDR\d[xX]?|DDR\d|Unified|Unifiée)", s, re.I)
    val = float(m.group(1)) if m else None
    if val is not None and not 2 <= val <= 128:  # RAM plausible pour un laptop
        val = None
    return val, (typ.group(1).upper() if typ else None)


def parse_storage(s) -> float | None:
    """Capacité totale en Go : '512Go SSD + 1To HDD' -> 1536 ; '1 To' -> 1024."""
    s = norm_txt(s)
    if s is None:
        return None
    total = 0.0
    for num, unit in re.findall(r"(\d+(?:[.,]\d+)?)\s*(to|tb|go|gb)\b", s, re.I):
        v = float(num.replace(",", "."))
        total += v * 1024 if unit.lower() in ("to", "tb") else v
    return total if total >= 32 else None


def parse_screen(s) -> tuple[float | None, float | None]:
    """'14″ FHD (1920×1080)' -> (14.0, 2.07 Mpx). Les deux peuvent manquer."""
    s = norm_txt(s)
    if s is None:
        return None, None
    size = None
    m = re.search(r"(\d{2}(?:[.,]\d)?)\s*(?:\"|″|''|”|pouces?|inch|po\b)", s, re.I)
    if m:
        size = float(m.group(1).replace(",", "."))
    if size is not None and not 10 <= size <= 19:
        size = None
    px = None
    r = re.search(r"(\d{3,4})\s*[x×*]\s*(\d{3,4})", s)
    if r:
        px = int(r.group(1)) * int(r.group(2)) / 1e6
    else:  # libellés courants sans résolution explicite
        for lab, val in (("4k", 8.29), ("uhd", 8.29), ("3k", 5.18),
                         ("2.8k", 4.93), ("2.5k", 4.10), ("qhd", 3.69),
                         ("2k", 4.10), ("wuxga", 2.30), ("fhd", 2.07),
                         ("full hd", 2.07), ("hd+", 1.44), ("hd", 1.05)):
            if re.search(rf"(?<![\w.]){re.escape(lab)}(?![\w])", s, re.I):
                px = val
                break
    return size, px


def parse_hz(s) -> float | None:
    s = norm_txt(s)
    if s is None:
        return None
    m = re.search(r"(\d{2,3})\s*hz", s, re.I)
    return float(m.group(1)) if m else None


def parse_months(s) -> float | None:
    """'3 mois' -> 3 ; '1 an' -> 12 ; '2 ans' -> 24."""
    s = norm_txt(s)
    if s is None:
        return None
    m = re.search(r"(\d+)\s*(mois|ans?|year|month)", s, re.I)
    if not m:
        return None
    n = float(m.group(1))
    return n if m.group(2).lower().startswith(("mois", "month")) else n * 12


def parse_weight(s) -> float | None:
    s = norm_txt(s)
    if s is None:
        return None
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(kg|g)\b", s, re.I)
    if not m:
        return None
    v = float(m.group(1).replace(",", "."))
    v = v / 1000 if m.group(2).lower() == "g" else v
    return v if 0.6 <= v <= 5 else None


def parse_battery(s) -> float | None:
    s = norm_txt(s)
    if s is None:
        return None
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(h|heures?)\b", s, re.I)
    return float(m.group(1).replace(",", ".")) if m else None


def parse_cpu(s) -> dict:
    """
    Déduit marque, gamme (tier 1..5) et génération d'un libellé de CPU.

    Tier : 1 = entrée de gamme (Celeron, Pentium, N100, Athlon),
           2 = i3 / Ryzen 3 / Core 3, 3 = i5 / Ryzen 5 / Ultra 5 / M1,
           4 = i7 / Ryzen 7 / Ultra 7 / M2-M4, 5 = i9 / Ryzen 9 / Ultra 9 / HX /
           M Pro-Max. Échelle ordinale assumée et documentée dans le rapport.
    """
    out = {"cpu_marque": None, "cpu_tier": None, "cpu_generation": None}
    s = norm_txt(s)
    if s is None:
        return out
    # Tirets Unicode (‑ – —) et symboles ™ ® des fiches : on normalise d'abord
    t = re.sub(r"[\u2010-\u2015]", "-", s.lower()).replace("™", "").replace("®", "")
    tier = {"3": 2.0, "5": 3.0, "7": 4.0, "9": 5.0}
    # « M5-6Y57 » est un Intel Core m5 (2015), pas une puce Apple M5
    if "apple" in t or (re.search(r"\bm[1-5]\b(?!-)", t) and not re.search(r"intel|core", t)):
        out["cpu_marque"] = "Apple"
        m = re.search(r"\bm([1-5])\b", t)
        if m:
            out["cpu_generation"] = float(m.group(1))
            out["cpu_tier"] = 5.0 if re.search(r"\b(pro|max|ultra)\b", t) else (
                3.0 if m.group(1) == "1" else 4.0)
        return out
    if "snapdragon" in t or "qualcomm" in t:
        out.update(cpu_marque="Qualcomm", cpu_tier=4.0 if "elite" in t else 3.0)
        return out
    # AMD avant Intel : « Octo-Core » contient « core » mais n'est pas un Intel
    if re.search(r"ryzen|\bamd\b|athlon|\br[3579]\s*-?\s*\d{4}", t):
        out["cpu_marque"] = "AMD"
        m = (re.search(r"ryzen\s*(?:ai\s*)?([3579])(?:\s*(?:pro|hx))*\s*-?\s*(\d{3,4})?", t)
             or re.search(r"\br([3579])\s*-?\s*(\d{4})", t))
        if m:
            out["cpu_tier"] = tier[m.group(1)]
            if m.group(2):  # Ryzen AI 3xx = génération 9 ; sinon 1er chiffre du modèle
                out["cpu_generation"] = 9.0 if len(m.group(2)) == 3 else float(m.group(2)[0])
        elif "athlon" in t:
            out["cpu_tier"] = 1.0
        return out
    if "intel" in t or re.search(r"\bi[3579]\b|core|celeron|pentium|ultra\s*[579]", t):
        out["cpu_marque"] = "Intel"
        u = re.search(r"ultra\s*([579])(?:\s*-?\s*(\d{3}))?", t)
        m = re.search(r"\bi([3579])\s*-?\s*(\d{4,5})", t)
        c = re.search(r"core\s*([3579])\s*-?\s*(\d{3})(?!\d)", t)
        if u:  # Core Ultra 1xx = génération 14, 2xx = génération 15
            out["cpu_tier"] = tier[u.group(1)]
            out["cpu_generation"] = 13.0 + float(u.group(2)[0]) if u.group(2) else None
        elif m:
            out["cpu_tier"] = tier[m.group(1)]
            num = m.group(2)
            # i7-13620H / i7-10750H (5 chiffres) et i5-1145G7 / i5-1235U (4 chiffres
            # commençant par 1) -> 2 premiers chiffres ; i5-8250U -> 1er chiffre
            out["cpu_generation"] = float(num[:2]) if (len(num) == 5 or num[0] == "1") else float(num[0])
        elif c:  # Core 5 / 7 / 9 sans « Ultra » (2024-2025) : génération 14
            out["cpu_tier"] = tier[c.group(1)]
            out["cpu_generation"] = 14.0
        elif re.search(r"\bi([3579])\b", t):
            out["cpu_tier"] = tier[re.search(r"\bi([3579])\b", t).group(1)]
        elif re.search(r"celeron|pentium|\bn\d{3,4}\b|atom|\bm[357]-\d", t):  # Core m = basse conso
            out["cpu_tier"] = 1.0
        if out["cpu_tier"] and re.search(r"\d{3,5}hx\b", t):
            out["cpu_tier"] = 5.0  # puces HX = haut de gamme desktop-class
    return out


def parse_gpu(s) -> tuple[bool | None, float | None]:
    """(gpu_dedie, vram_go). Intel UHD/Iris/Arc intégré et Radeon Graphics = intégré."""
    s = norm_txt(s)
    if s is None:
        return None, None
    t = s.lower()
    dedicated = bool(re.search(r"rtx|gtx|radeon\s*rx|\brx\s*\d{4}|quadro|\barc\s*a\d|\bmx\s*\d{3}", t))
    m = re.search(r"(\d{1,2})\s*(?:go|gb)", t)
    vram = float(m.group(1)) if (dedicated and m) else (0.0 if not dedicated else None)
    return dedicated, vram


def norm_brand(name, brand=None) -> str | None:
    """Marque harmonisée (« HP », « Hp », « Hewlett-Packard » -> « HP »)."""
    for cand in (brand, name):
        c = norm_txt(cand)
        if not c:
            continue
        low = strip_accents(c.lower())
        for key, val in BRAND_MAP.items():
            if re.search(rf"\b{re.escape(key)}\b", low):
                return val
    first = norm_txt(name)
    return first.split()[0].capitalize() if first else None


def norm_condition(s, name="") -> str:
    t = strip_accents(f"{norm_txt(s) or ''} {name or ''}".lower())
    if "recondition" in t or "refurb" in t:
        return "Reconditionné"
    if "utilis" in t or "occasion" in t or "used" in t:
        return "Occasion"
    return "Neuf"


def norm_os(s) -> str | None:
    t = strip_accents((norm_txt(s) or "").lower())
    if not t:
        return None
    if "mac" in t:
        return "macOS"
    if "win" in t:
        return "Windows"
    if "chrome" in t:
        return "ChromeOS"
    if "free" in t or "sans" in t or "dos" in t or "linux" in t or "ubuntu" in t:
        return "Sans OS / Linux"
    return "Autre"


def category_from_url(url) -> str:
    u = (url or "").lower()
    if "gamer" in u or "gaming" in u:
        return "Gamer"
    if "pro" in u or "business" in u or "station" in u:
        return "Professionnel"
    return "Multimédia"


# ----------------------------------------------------------------------------
# Repérage des champs de la fiche technique (noms variables d'une fiche à l'autre)
# ----------------------------------------------------------------------------
def find_field(row: pd.Series, *keywords, exclude=()) -> str | None:
    """Renvoie la 1re valeur non vide d'une colonne dont le nom contient un mot-clé."""
    for col in row.index:
        c = strip_accents(str(col).lower())
        if any(k in c for k in keywords) and not any(e in c for e in exclude):
            v = norm_txt(row[col])
            if v:
                return v
    return None


def _after(text: str, word: str, span: int = 60) -> str:
    """Morceau de texte qui suit un mot (« ... un poids d'environ 2.2 kg »)."""
    m = re.search(rf"{word}(.{{0,{span}}})", strip_accents(text or "").lower())
    return m.group(1) if m else ""


# ----------------------------------------------------------------------------
# Étape 1 du nettoyage : formats -> table typée (une ligne = une offre)
# ----------------------------------------------------------------------------
def parse_raw(raw: pd.DataFrame) -> pd.DataFrame:
    """
    Transforme le fichier brut (texte, notations hétérogènes) en table typée.
    Quand la fiche technique ne donne pas un champ, on le cherche dans le titre
    du produit (« ... i7-13620H 16GB DDR5 512Go SSD ... »).
    """
    rows = []
    for _, r in raw.iterrows():
        name = norm_txt(r.get("nom")) or ""
        desc = norm_txt(r.get("description")) or ""
        cpu_txt = find_field(r, "type de processeur", "processeur", "cpu",
                             exclude=("gamme", "frequence", "graphique")) or name
        cpu = parse_cpu(cpu_txt)
        if cpu["cpu_tier"] is None:  # la gamme seule (« Intel Core i5 ») aide
            g = parse_cpu(find_field(r, "gamme processeur") or name)
            cpu = {k: cpu[k] or g[k] for k in cpu}
        ram, ram_type = parse_ram(find_field(r, "ram", "memoire vive") or "")
        if ram is None:
            ram, ram_type = parse_ram(name)
        sto_txt = " + ".join(filter(None, [
            find_field(r, "ssd", "capacite de disque"), find_field(r, "disque dur", "hdd"),
            find_field(r, "stockage", exclude=("ssd",))]))
        sto = parse_storage(sto_txt) or parse_storage(
            re.sub(r"\d+\s*(go|gb)\s*(ddr\d|ram|lpddr\d\w*)", "", name, flags=re.I))
        # Taille et résolution sont parfois dans deux champs distincts : on les joint
        scr_txt = " ".join(filter(None, [find_field(r, k, exclude=("frequence",)) for k in
                                         ("ft_ecran", "taille", "resolution", "affichage", "dalle")]))
        size, px = parse_screen(scr_txt or "")
        size2, px2 = parse_screen(name)
        hz = parse_hz(find_field(r, "frequence verticale", "rafraichissement",
                                 "frequence ecran") or "") or parse_hz(scr_txt) or parse_hz(name)
        gpu_txt = find_field(r, "carte graphique", "graphique", "gpu") or name
        gpu_ded, vram = parse_gpu(gpu_txt)
        if gpu_ded and vram is None:  # VRAM souvent seulement dans le titre : « RTX 5070 Ti 12GB »
            m = re.search(r"(?:rtx|gtx|rx)\s*\d{3,4}\s*(?:ti|m|s)?\s*(\d{1,2})\s*g", name, re.I)
            vram = float(m.group(1)) if m else None
        rows.append({
            "nom": name or None,
            "url": norm_txt(r.get("url")),
            "reference": norm_txt(r.get("reference")),
            "marque": norm_brand(name, r.get("marque")),
            "categorie": category_from_url(r.get("url")),
            "etat": norm_condition(r.get("etat"), name),
            "disponible": None if norm_txt(r.get("disponibilite")) is None else
            not bool(re.search(r"rupture|indispo|out of stock|outofstock",
                               str(r.get("disponibilite")), re.I)),
            "prix_mad": to_number(r.get("prix")),
            "ancien_prix_mad": to_number(r.get("ancien_prix")),
            "cpu_modele": norm_txt(cpu_txt) if cpu_txt != name else None,
            # Série H / HX / HS = processeurs performants (vs U / V basse consommation)
            "cpu_serie_h": bool(re.search(r"\d{3,5}\s*(h|hx|hs|hk)\b", f"{cpu_txt} {name}", re.I)),
            **cpu,
            "ram_go": ram, "ram_type": ram_type,
            "stockage_go": sto,
            "ecran_pouces": size or size2,
            "pixels_mp": px or px2,
            "frequence_hz": hz,
            "gpu": norm_txt(gpu_txt) if gpu_txt != name else None,
            "gpu_dedie": gpu_ded, "gpu_vram_go": vram,
            "os": norm_os(find_field(r, "systeme", "ft_os")),
            "garantie_mois": parse_months(find_field(r, "garantie")),
            "poids_kg": parse_weight(find_field(r, "poids")) or parse_weight(_after(desc, "poids")),
            "autonomie_h": parse_battery(find_field(r, "autonomie", "batterie"))
            or parse_battery(_after(desc, "autonomie")),
            "source": norm_txt(r.get("source")),
            "date_collecte": norm_txt(r.get("date_collecte")),
        })
    df = pd.DataFrame(rows)
    # Un prix nul ou absurde est un manquant caché, pas une vraie valeur
    df.loc[~df["prix_mad"].between(500, 200_000), "prix_mad"] = np.nan
    # Si l'ancien prix est inférieur ou égal au prix, ce n'est pas une remise
    df.loc[df["ancien_prix_mad"] <= df["prix_mad"], "ancien_prix_mad"] = np.nan
    df["gpu_dedie"] = df["gpu_dedie"].map({True: "Oui", False: "Non"})
    return df


def hidden_missing_report(raw: pd.DataFrame) -> pd.DataFrame:
    """Compte les manquants visibles (NaN) et cachés (0, tiret, N/A...) par colonne."""
    out = []
    for c in raw.columns:
        s = raw[c]
        visible = s.isna().sum()
        hidden = s.dropna().astype(str).str.strip().str.lower().isin(HIDDEN_NA).sum()
        out.append({"colonne": c, "manquants_visibles": int(visible),
                    "manquants_caches": int(hidden),
                    "taux_total_%": round(100 * (visible + hidden) / max(len(s), 1), 1)})
    return pd.DataFrame(out).sort_values("taux_total_%", ascending=False)


# ----------------------------------------------------------------------------
# Variables créées et score (Partie 5, réutilisées par l'application)
# ----------------------------------------------------------------------------
def _minmax(s: pd.Series) -> pd.Series:
    lo, hi = s.min(), s.max()
    return (s - lo) / (hi - lo) if hi > lo else s * 0 + 0.5


def component_scores(df: pd.DataFrame) -> pd.DataFrame:
    """
    Sous-scores 0..1 par critère. On passe RAM et stockage en log2 : passer de 8
    à 16 Go apporte autant que de 16 à 32 Go (rendement décroissant).
    """
    # CPU : gamme + génération (normalisée par fabricant, 0..1) x 2,5 + bonus série H.
    # Un i7-8550U (2017, basse conso) est bien plus lent qu'un i5-12450H : la
    # génération et la série pèsent autant que la gamme dans les benchmarks.
    gen = df["cpu_generation"].fillna(df["cpu_generation"].median())
    gen_norm = gen.groupby(df["cpu_marque"].fillna("?")).transform(
        lambda g: (g - g.min()) / ((g.max() - g.min()) or 1))
    h_series = df.get("cpu_serie_h", pd.Series(False, index=df.index)).fillna(False).astype(bool)
    cpu = df["cpu_tier"].fillna(df["cpu_tier"].median()) + 2.5 * gen_norm + 0.5 * h_series
    ram = np.log2(df["ram_go"].clip(lower=2))
    sto = np.log2(df["stockage_go"].clip(lower=32))
    gpu = df["gpu_dedie"].eq("Oui").astype(float) * 2 + np.log2(1 + df["gpu_vram_go"].fillna(0))
    ecran = np.log2(df["pixels_mp"].fillna(2.07)) + (df["frequence_hz"].fillna(60) >= 120) * 0.5
    return pd.DataFrame({"cpu": _minmax(cpu), "ram": _minmax(ram),
                         "stockage": _minmax(sto), "gpu": _minmax(gpu),
                         "ecran": _minmax(ecran)}, index=df.index)


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    """Crée les variables métier (Partie 5.1)."""
    d = df.copy()
    comp = component_scores(d)
    d["score_performance"] = 100 * sum(comp[k] * w for k, w in SCORE_COMPONENTS.items())
    d["rapport_score_prix"] = d["score_performance"] / (d["prix_mad"] / 1000)
    d["prix_par_go_ram"] = d["prix_mad"] / d["ram_go"]
    d["remise_pct"] = (100 * (d["ancien_prix_mad"] - d["prix_mad"]) / d["ancien_prix_mad"]).fillna(0)
    d["classe_budget"] = pd.cut(d["prix_mad"], [0, 5000, 8000, 12000, 18000, np.inf],
                                labels=["< 5k", "5-8k", "8-12k", "12-18k", "> 18k"])
    d["marque_premium"] = d["marque"].isin(PREMIUM_BRANDS).map({True: "Premium", False: "Standard"})
    return d


def user_score(df: pd.DataFrame, weights: dict) -> pd.Series:
    """
    Score de recommandation 0..100 selon les poids de l'utilisateur.
    weights : {'prix':..., 'cpu':..., 'ram':..., 'stockage':..., 'gpu':..., 'ecran':...}
    Le prix compte « à l'envers » : moins cher = meilleur, en log (100 MAD de
    plus pèse moins sur un PC à 20 000 MAD que sur un PC à 4 000 MAD).
    """
    comp = component_scores(df)
    comp["prix"] = 1 - _minmax(np.log(df["prix_mad"]))
    tot = sum(weights.values()) or 1
    return 100 * sum(comp[k] * w for k, w in weights.items() if k in comp) / tot


# ----------------------------------------------------------------------------
# Graphiques : style commun (titre = message, axes avec unités, palette daltonien)
# ----------------------------------------------------------------------------
def plot_style():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 150, "axes.spines.top": False,
        "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.25,
        "axes.titleweight": "bold", "axes.titlesize": 11, "font.size": 9,
        "axes.prop_cycle": matplotlib.cycler(color=PALETTE),
    })
    return plt


def latest_raw(raw_dir) -> "Path":
    from pathlib import Path
    files = sorted(Path(raw_dir).glob("laptops_raw_*.csv"))
    if not files:
        raise FileNotFoundError(f"Aucun fichier laptops_raw_*.csv dans {raw_dir} : lancez d'abord 01_scrape.py")
    return files[-1]

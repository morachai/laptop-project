# -*- coding: utf-8 -*-
"""
01_scrape.py — Collecte des PC portables sur Ultrapc.ma (scraping).

Source : https://www.ultrapc.ma/19-pc-portables (catégorie « PC Portables »).

Cadre légal respecté (cf. rapport, section 2) :
  * robots.txt lu et vérifié AVANT chaque URL (urllib.robotparser) ; les pages
    catégorie (?page=N) et produit ne sont pas interdites ;
  * le robot s'identifie (User-Agent avec contact) ;
  * au moins 1 s entre deux requêtes (DELAY = 1.5 s par prudence) ;
  * aucune donnée personnelle collectée (pas d'avis clients, pas de noms) ;
  * aucune protection contournée : en cas de 403/429/CAPTCHA, on S'ARRÊTE.

Pourquoi requests + BeautifulSoup et pas Playwright ? Ultrapc est un site
PrestaShop rendu côté serveur : le prix et la fiche technique sont déjà dans
le HTML. Un navigateur sans tête serait plus lent et plus lourd pour le site.

Sortie : data/raw/laptops_raw_AAAA-MM-JJ.csv (jamais modifié ensuite).

Usage :
    python src/01_scrape.py                 # collecte complète
    python src/01_scrape.py --max-pages 2   # test rapide (2 pages de liste)
"""
from __future__ import annotations

import argparse
import json
import logging
import re
import sys
import time
from datetime import date
from pathlib import Path
from urllib import robotparser
from urllib.parse import urljoin, urlparse

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE = "https://www.ultrapc.ma"
CATEGORY_URL = f"{BASE}/19-pc-portables"
CONTACT = "moraleschaimae@gmail.com"
USER_AGENT = (f"LaptopStudyBot/1.0 (projet academique Data Engineering, "
              f"non commercial; contact: {CONTACT})")
DELAY = 1.5           # secondes entre deux requêtes (>= 1 s exigé)
TIMEOUT = 20
MAX_RETRIES = 3
ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"

# Lien produit Ultrapc : /<sous-categorie>/<id>-<slug>.html
PRODUCT_RE = re.compile(r"^https://www\.ultrapc\.ma/[a-z0-9-]+/\d+-[^/?#]+\.html$")
# Sous-catégories de portables observées : pc-portables-gamer, pc-portables-multimedia,
# zone Apple (macbook-...). Exclut amd-ryzen-7 (PC de bureau), enceinte-pc, souris...
LAPTOP_SEGMENT_RE = re.compile(r"portable|macbook|apple", re.I)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("scrape")


class BlockedError(RuntimeError):
    """Le site refuse l'accès : on arrête, on ne contourne pas."""


# ----------------------------------------------------------------------------
# HTTP poli
# ----------------------------------------------------------------------------
class PoliteSession:
    def __init__(self):
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "fr-FR,fr;q=0.9"})
        # robots.txt lu avec NOTRE User-Agent : robotparser.read() utilise celui de
        # Python (« Python-urllib »), souvent refusé -> tout serait jugé interdit.
        self.robots = robotparser.RobotFileParser()
        r = self.s.get(f"{BASE}/robots.txt", timeout=TIMEOUT)
        if r.status_code != 200:
            raise BlockedError(f"robots.txt illisible (HTTP {r.status_code}) : arrêt par prudence.")
        self.robots.parse(r.text.splitlines())
        log.info("robots.txt lu (%s lignes)", len(r.text.splitlines()))
        self.last = 0.0
        self.n_requests = 0

    def get(self, url: str) -> str | None:
        """HTML de la page, ou None si absente (404). Lève BlockedError si bloqué."""
        if not self.robots.can_fetch(USER_AGENT, url):
            log.warning("Interdit par robots.txt, ignoré : %s", url)
            return None
        for attempt in range(1, MAX_RETRIES + 1):
            wait = DELAY - (time.time() - self.last)
            if wait > 0:
                time.sleep(wait)
            self.last = time.time()
            self.n_requests += 1
            try:
                r = self.s.get(url, timeout=TIMEOUT)
            except requests.RequestException as e:
                log.warning("Erreur réseau (%s/%s) %s : %s", attempt, MAX_RETRIES, url, e)
                time.sleep(DELAY * 2 ** attempt)
                continue
            if r.status_code == 404:
                log.warning("Page absente (404) : %s", url)
                return None
            if r.status_code in (403, 429):
                raise BlockedError(f"HTTP {r.status_code} sur {url} : arrêt de la collecte.")
            if r.status_code >= 500:
                log.warning("Erreur serveur %s (%s/%s) : %s", r.status_code, attempt, MAX_RETRIES, url)
                time.sleep(DELAY * 2 ** attempt)
                continue
            if re.search(r"captcha|cf-challenge", r.text[:5000], re.I):
                raise BlockedError(f"CAPTCHA détecté sur {url} : arrêt (pas de contournement).")
            return r.text
        log.error("Abandon après %s essais : %s", MAX_RETRIES, url)
        return None


# ----------------------------------------------------------------------------
# Parsing des pages
# ----------------------------------------------------------------------------
def parse_listing(html: str) -> tuple[list[str], int | None]:
    """Liens produits d'une page de liste + nombre total annoncé (« Il y a N produits »)."""
    soup = BeautifulSoup(html, "lxml")
    # La page contient aussi des blocs latéraux (« Nouveautés », « En promo »...)
    # avec des PC de bureau, enceintes, cartes mères : on ne garde que les liens
    # des sous-catégories de portables (filtre sur le chemin de l'URL).
    links = []
    for a in soup.select("a[href]"):
        href = urljoin(BASE, a["href"].split("#")[0].split("?")[0])
        first_segment = urlparse(href).path.strip("/").split("/")[0]
        if (PRODUCT_RE.match(href) and LAPTOP_SEGMENT_RE.search(first_segment)
                and href not in links):
            links.append(href)
    m = re.search(r"Il y a\s+([\d\s\u202f\xa0]+)\s+produits?", soup.get_text(" "))
    total = int(re.sub(r"\D", "", m.group(1))) if m else None
    return links, total


def _text(el) -> str | None:
    return re.sub(r"\s+", " ", el.get_text(" ")).strip() if el else None


def _jsonld_product(soup: BeautifulSoup) -> dict:
    """Bloc JSON-LD schema.org/Product s'il existe (prix, marque, état, stock)."""
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string or "")
        except (json.JSONDecodeError, TypeError):
            continue
        items = data if isinstance(data, list) else data.get("@graph", [data])
        for it in items:
            if isinstance(it, dict) and it.get("@type") in ("Product", ["Product"]):
                return it
    return {}


def parse_product(html: str, url: str) -> dict:
    """
    Extrait une fiche produit. Chaque champ est cherché à plusieurs endroits
    (balises meta, microdonnées, JSON-LD, texte) : si un champ manque, on met
    None au lieu de planter — le nettoyage décidera.
    """
    soup = BeautifulSoup(html, "lxml")
    ld = _jsonld_product(soup)
    offers = ld.get("offers") or {}
    if isinstance(offers, list):
        offers = offers[0] if offers else {}

    def meta(*names):
        for n in names:
            t = soup.find("meta", attrs={"property": n}) or soup.find("meta", attrs={"itemprop": n})
            if t and t.get("content"):
                return t["content"].strip()
        return None

    price = (meta("product:price:amount", "price") or offers.get("price")
             or _text(soup.select_one(".current-price [content], .current-price, .product-price")))
    brand = ld.get("brand")
    brand = brand.get("name") if isinstance(brand, dict) else brand
    brand = brand or meta("product:brand") or (
        soup.select_one(".product-manufacturer img") or {}).get("alt")
    cond = ld.get("itemCondition") or meta("product:condition") or _text(
        soup.select_one(".product-condition, #product-condition"))
    avail = offers.get("availability") or _text(
        soup.select_one("#product-availability, .product-availability"))
    if not avail:  # 1re mention dans la page = bloc du produit (avant les suggestions)
        m = re.search(r"Rupture de stock|En stock|Sur commande|Non disponible", soup.get_text(" "))
        avail = m.group(0) if m else None
    if not cond:  # Ultrapc : un bloc « État » suivi de « Neuf / Occasion / Reconditionné »
        lab = soup.find(string=re.compile(r"^\s*État\s*:?\s*$"))
        nxt = lab.parent.find_next_sibling() if lab else None
        cond = _text(nxt)
    ref = ld.get("sku") or _text(soup.select_one("[itemprop=sku], .product-reference span"))
    if not ref:
        lab = soup.find(string=re.compile(r"Référence\s*:"))
        ref = re.sub(r"^.*Référence\s*:\s*", "", _text(lab.parent.parent)) if lab else None
    # Description : le poids n'apparaît souvent que là (« un poids d'environ 2.2 kg »)
    desc = _text(soup.select_one("#description, .product-description"))

    row = {
        "nom": _text(soup.select_one("h1")) or ld.get("name"),
        "url": url,
        "prix": price,
        "ancien_prix": _text(soup.select_one(".regular-price")),
        "marque": brand,
        "reference": ref,
        "etat": cond.rsplit("/", 1)[-1] if cond else None,
        "disponibilite": avail.rsplit("/", 1)[-1] if avail else None,
        "description": desc[:1500] if desc else None,
    }
    # Fiche technique : paires <dt>/<dd> (PrestaShop) ou lignes de tableau
    feats = {}
    for dt in soup.select("dl.data-sheet dt, .product-features dt, dt.name"):
        dd = dt.find_next_sibling("dd")
        k, v = _text(dt), _text(dd)
        if k and v and k not in feats:
            feats[k] = v
    if not feats:  # fiche sans classe connue : toute liste de définitions
        for dt in soup.select("dl dt"):
            dd = dt.find_next_sibling("dd")
            k, v = _text(dt), _text(dd)
            if k and v and k not in feats:
                feats[k] = v
    if not feats:
        for tr in soup.select("table tr"):
            cells = tr.find_all(["th", "td"])
            if len(cells) == 2 and _text(cells[0]) and _text(cells[1]):
                feats.setdefault(_text(cells[0]), _text(cells[1]))
    row.update({f"ft_{k}": v for k, v in feats.items()})
    return row


# ----------------------------------------------------------------------------
# Collecte
# ----------------------------------------------------------------------------
def collect(max_pages: int | None = None) -> tuple[pd.DataFrame, int | None]:
    sess = PoliteSession()
    links, expected, page = [], None, 1
    while True:
        url = CATEGORY_URL if page == 1 else f"{CATEGORY_URL}?page={page}"
        html = sess.get(url)
        if html is None:
            log.error("Page de liste illisible : %s", url)
            break
        new, total = parse_listing(html)
        expected = expected or total
        new = [u for u in new if u not in links]
        log.info("Page %s : %s nouveaux liens (total %s / annoncé %s)", page, len(new), len(links) + len(new), expected)
        if not new:  # page vide ou qui répète la précédente : fin de pagination
            break
        links += new
        page += 1
        if max_pages and page > max_pages:
            break

    rows = []
    for i, u in enumerate(links, 1):
        html = sess.get(u)
        if html is None:
            continue
        try:
            row = parse_product(html, u)
        except Exception as e:  # une fiche cassée ne doit pas arrêter la collecte
            log.warning("Fiche illisible %s : %s", u, e)
            continue
        row["source"] = "Ultrapc.ma"
        row["date_collecte"] = date.today().isoformat()
        rows.append(row)
        if i % 50 == 0:
            log.info("%s / %s fiches", i, len(links))
    log.info("Requêtes envoyées : %s", sess.n_requests)
    return pd.DataFrame(rows), expected


def control(df: pd.DataFrame, expected: int | None) -> None:
    """Contrôle de collecte (Partie 2.4)."""
    print("\n=== Contrôle de collecte ===")
    print(f"Lignes obtenues : {len(df)} / annoncées par le site : {expected}")
    print(f"Colonnes : {df.shape[1]}")
    print(f"Doublons d'URL : {df['url'].duplicated().sum()}")
    print(f"Doublons nom+prix : {df.duplicated(['nom', 'prix']).sum()}")
    print("Taux de remplissage des colonnes principales :")
    main = ["nom", "prix", "ancien_prix", "marque", "etat", "disponibilite"]
    print((df[main].notna().mean() * 100).round(1).to_string())
    ft = [c for c in df.columns if c.startswith("ft_")]
    print(f"Champs de fiche technique distincts : {len(ft)}")
    print((df[ft].notna().mean() * 100).round(1).sort_values(ascending=False).head(15).to_string())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-pages", type=int, default=None)
    args = ap.parse_args()
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    out = RAW_DIR / f"laptops_raw_{date.today().isoformat()}.csv"
    if out.exists():
        sys.exit(f"{out} existe déjà : les données brutes ne sont jamais écrasées.")
    try:
        df, expected = collect(args.max_pages)
    except BlockedError as e:
        sys.exit(f"Collecte arrêtée : {e}")
    if df.empty:
        sys.exit("Aucune ligne collectée.")
    df.to_csv(out, index=False, encoding="utf-8")
    log.info("Données brutes enregistrées : %s", out)
    control(df, expected)


if __name__ == "__main__":
    main()

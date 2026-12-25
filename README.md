# Quel PC portable offre le meilleur rapport prix / caractéristiques ?

Projet de Data Engineering — Module *Analyse des données*, CI2 2026/2027, Pr. Mohamed LAZAAR.

**Équipe :** Chaimae Elhajoui · Oussama Drif

Du web jusqu'à une application d'aide à la décision : on collecte les PC portables vendus sur
[Ultrapc.ma](https://www.ultrapc.ma/19-pc-portables), on les nettoie, on les explore, on réduit la
dimension (ACP), puis une application Streamlit recommande un modèle selon le budget et les priorités
de l'acheteur.

## Installation

```bash
git clone <url-du-depot>
cd laptop-project
python -m venv .venv
# Windows : .venv\Scripts\activate    |   macOS / Linux : source .venv/bin/activate
pip install -r requirements.txt
```

Python 3.10 ou plus récent.

## Lancer le pipeline (dans l'ordre)

| Étape | Commande | Produit |
|---|---|---|
| Collecte (≈ 15 min, 1,5 s entre requêtes) | `python src/01_scrape.py` | `data/raw/laptops_raw_AAAA-MM-JJ.csv` |
| Test rapide de la collecte (2 pages) | `python src/01_scrape.py --max-pages 2` | idem, ~64 lignes |
| Nettoyage (Partie 4) | `python src/02_clean.py` | `data/clean/laptops_clean.csv`, `outputs/*`, figures |
| Exploration (Partie 3) | `python src/03_explore.py` | figures 1 à 6, `outputs/constats.txt` |
| Transformations, sélection, ACP (Partie 5) | `python src/04_transform_reduce.py` | `data/clean/laptops_features.csv`, figures 7 à 9 |
| Bonus ML | `python src/05_model_bonus.py` | `models/model_bundle.joblib`, figure 10 |
| Application | `streamlit run app/streamlit_app.py` | http://localhost:8501 |
| Tests du parsing | `python -m pytest tests/` | — |

Le fichier brut daté n'est **jamais modifié** : `01_scrape.py` refuse d'écraser un fichier existant,
et le nettoyage écrit dans `data/clean/`.

> Le nettoyage (02) tourne avant l'exploration (03) parce que les graphiques ont besoin de
> nombres : le brut contient du texte (« 16 Go DDR5 », « 13 999,00 MAD »). Le rapport suit
> l'ordre de l'énoncé.

## Organisation du dépôt

```
laptop-project/
├── README.md, requirements.txt
├── data/raw/          données brutes datées (jamais modifiées)
├── data/clean/        données propres + variables créées
├── src/
│   ├── laptops_lib.py        fonctions partagées (parsing, score) — utilisées aussi par l'app
│   ├── 01_scrape.py          collecte (requests + BeautifulSoup, robots.txt, User-Agent, délai)
│   ├── 02_clean.py           Partie 4 : formats, manquants (3 traitements), aberrants (IQR + Isolation Forest)
│   ├── 03_explore.py         Partie 3 : statistiques, 6 graphiques, 3 constats
│   ├── 04_transform_reduce.py Partie 5 : variables créées, échelles, encodage, sélection, ACP
│   └── 05_model_bonus.py     Bonus : cible « bonne affaire », 3 modèles x 3 versions des données
├── app/streamlit_app.py      Partie 6 : application d'aide à la décision
├── models/                   modèle entraîné (bonus)
├── outputs/                  tableaux produits par les scripts (cités dans le rapport)
├── report/                   rapport, présentation, script vidéo, figures
└── tests/                    tests du parsing
```

## Cadre légal de la collecte

* `robots.txt` d'Ultrapc lu : les pages catégorie (`?page=N`) et produit ne sont pas interdites,
  aucun `Crawl-delay` imposé. Le script vérifie chaque URL avec `urllib.robotparser`.
* Les conditions du site (conditions de vente) ne contiennent pas de clause sur la réutilisation
  du contenu ni sur l'extraction automatisée. Usage académique, non commercial, source citée.
* Le robot s'identifie : `LaptopStudyBot/1.0 (... contact: moraleschaimae@gmail.com)`.
* 1,5 s entre deux requêtes, aucune donnée personnelle (pas d'avis ni de noms de clients),
  arrêt immédiat en cas de blocage (403, 429, CAPTCHA) : aucune protection n'est contournée.

## Livrables

* Rapport : `report/rapport.pdf` (source : `report/rapport.md`, régénérer avec `sh report/build_pdf.sh` depuis `report/`)
* Présentation : `report/presentation.md`
* Script de la démo vidéo : `report/script_video_demo.md`
* Démo vidéo (5 min, sous-titrée) : `report/demo_video.mp4`

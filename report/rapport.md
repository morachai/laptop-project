---
title: "Quel ordinateur portable offre le meilleur rapport prix / caractéristiques ?"
subtitle: "Projet Analyse des données (Data Engineering) — CI2, 2026/2027 — Pr. Mohamed LAZAAR"
author: "Chaimae Elhajoui · Oussama Drif"
date: "Décembre 2026"
lang: fr
header-includes:
  - \makeatletter\def\fps@figure{!htp}\makeatother
---

# Résumé

Nous avons collecté par scraping les **607 ordinateurs portables** proposés par le site marocain Ultrapc.ma le 20 décembre 2026, avec leur prix et leur fiche technique. Après nettoyage (formats, valeurs manquantes, valeurs aberrantes), exploration, création d'un score de performance et analyse en composantes principales, nous répondons à la question : **à budget donné, quel laptop offre le plus de performances par dirham ?**

Trois résultats principaux :

1. **Le prix suit surtout la carte graphique et l'écran rapide** (VRAM : ρ = 0,85 ; fréquence d'affichage : ρ = 0,81). Une seule dimension, « puissance et prix », résume 56 % de l'information (premier axe de l'ACP).
2. **L'occasion offre nettement plus de performances par dirham** : 6,3 points de score pour 1 000 MAD contre 4,2 pour le neuf. En contrepartie, le processeur est plus ancien (génération médiane 10 contre 12) et la garantie plus courte (3 mois contre 12).
3. **Le rapport score/prix baisse quand le budget monte** : 7,3 points / 1 000 MAD sous 5 000 MAD, 2,9 au-delà de 18 000 MAD. Payer plus achète de la performance, mais chaque dirham supplémentaire en achète moins.

L'application Streamlit permet à un acheteur non spécialiste de fixer son budget, ses contraintes (état, RAM minimale) et le poids de chaque critère, puis de voir le classement des modèles recommandés se mettre à jour. Le bonus d'apprentissage automatique prédit si une offre sera une « bonne affaire » avec un F1 macro de 0,81 sur le jeu de test, contre 0,35 pour la référence naïve.


# 1. Question métier et cadrage

## 1.1 La question

> **Parmi les PC portables vendus en ligne au Maroc, lesquels offrent le meilleur rapport entre prix et caractéristiques, selon le budget et les priorités de l'acheteur ?**

- **Qui se la pose :** un particulier (étudiant, freelance) ou le service achats d'une PME marocaine qui doit équiper ses employés.
- **Décision qui en dépend :** quel modèle acheter (à l'unité ou en lot) pour un budget plafond donné et des priorités données (processeur, mémoire, stockage, carte graphique, écran).
- **Resserrement :** nous nous limitons au marché marocain (prix TTC en dirhams) et à un vendeur spécialisé, ce qui garantit des fiches techniques comparables. La réponse est donnée **par classe de budget** plutôt que globalement : un rapport « performance par dirham » favorise toujours les machines les moins chères, ce qui n'aide pas un acheteur qui a besoin d'un minimum de puissance.

## 1.2 Motivation et hypothèses

Un même budget peut acheter des machines très différentes, et les fiches produits mélangent des dizaines de notations (« 16Go », « 16 GB DDR5 », « i5-1145G7 », « Ultra 7-258V »). Un acheteur non spécialiste ne peut pas comparer 600 fiches. Un score objectif et paramétrable lui fait gagner du temps et évite de surpayer une marque ou un argument marketing.

Hypothèses falsifiables, testées en section 7 :

- **H1** — Le prix par Go de RAM baisse quand le prix total augmente (effet de volume). *Test : corrélation de Spearman entre prix et prix par Go de RAM.*
- **H2** — À performances comparables, les marques premium (Apple, Razer, Microsoft) ont un rapport score/prix moins bon. *Test : test de Mann-Whitney sur le rapport score/prix.*
- **H3** — Les modèles d'occasion ou reconditionnés offrent un meilleur rapport score/prix que les neufs, au prix d'un processeur plus ancien. *Test : Mann-Whitney unilatéral, puis comparaison des générations de CPU et des garanties.*

## 1.3 Données nécessaires

**Une ligne = une offre d'un modèle de PC portable** sur le site, à la date de collecte.

| Variable | Type | Source |
|------------------------------------------|---------------------|-----------------|
| `nom`, `url`, `reference` | texte (identifiants) | fiche produit |
| `marque` | catégorielle | fiche (balise JSON-LD) |
| `categorie` (Gamer / Multimédia / Professionnel) | catégorielle | chemin de l'URL |
| `etat` (Neuf / Occasion / Reconditionné) | catégorielle | bloc « État » de la fiche |
| `prix_mad`, `ancien_prix_mad` | numériques | fiche produit |
| `cpu_modele`, puis `cpu_tier` (ordinal 1-5), `cpu_generation` | texte, numériques | fiche technique |
| `ram_go`, `stockage_go`, `ecran_pouces`, `pixels_mp`, `frequence_hz` | numériques | fiche technique |
| `gpu`, `gpu_dedie`, `gpu_vram_go` | texte, catégorielle, numérique | fiche technique |
| `os`, `garantie_mois` | catégorielle, numérique | fiche technique |
| `poids_kg`, `autonomie_h` | numériques (rarement publiés) | fiche ou description |

Variables créées (section 6) : `score_performance`, `rapport_score_prix`, `prix_par_go_ram`, `remise_pct`, `classe_budget`, `marque_premium`.

## 1.4 Cahier des charges

**Fonctions de l'application :** charger les données ; explorer avec des filtres ; choisir les traitements de préparation et voir leur effet ; afficher l'ACP ; recommander un modèle selon le budget, les contraintes et les poids des critères ; exporter en CSV ; prédire si une offre est une bonne affaire (bonus).

**Critères de réussite :**

| Critère | Résultat |
|----------------------------------------|----------------------------------------|
| Au moins 100 lignes, 8 variables dont 4 numériques et 1 catégorielle | oui 607 lignes, 31 variables (10 numériques d'analyse, 6 catégorielles) |
| Moins de 10 % de manquants sur les variables clés après nettoyage | oui 0 % |
| Le classement change quand on modifie les poids ou le budget | oui (section 8) |
| Aucun plantage sur fichier illisible, colonne absente, filtre vide | oui messages d'erreur |
| Les 3 hypothèses sont tranchées | oui (section 7) |


# 2. Collecte des données et cadre légal

## 2.1 Choix de la voie d'accès

| Voie | Disponibilité | Verdict |
|---------------------|--------------------------------|--------------------------|
| **Open data** (Kaggle « laptop prices ») | Jeux indiens ou européens, en roupies ou en euros, datés de 2017 à 2023 | Écarté : ne reflète pas le marché marocain actuel |
| **API** | Aucun vendeur marocain étudié ne publie d'API ouverte | Non applicable |
| **Scraping** | Pages publiques, sans connexion | **Retenu** (obligatoire pour au moins une source) |

Nous avons examiné trois sites marocains :

| Site | robots.txt | Décision |
|---------|------------------------------------|-----------------------------------|
| **Ultrapc.ma** | Pages catégorie (`?page=N`) et produit non interdites ; seuls les paramètres de filtre et de recherche, le panier, le compte et les dossiers techniques sont bloqués ; pas de `Crawl-delay` | **Retenu** |
| Jumia.ma | Scraping toléré si le robot s'identifie avec un contact et reste sous 200 requêtes/minute | Écarté : marketplace avec accessoires et titres hétérogènes |
| Electroplanet.ma | `Crawl-delay: 120` secondes ; `/catalog/` et le paramètre de pagination `p=` interdits | Écarté : pagination interdite |

**Conditions d'utilisation d'Ultrapc.** La page « Conditions d'utilisation » du site est en réalité un ensemble de conditions de vente (commande, livraison, garantie, retours). Elle ne contient **aucune clause** interdisant la réutilisation du contenu ou l'extraction automatisée ; seule une mention « © 2026 ULTRAPC S.A.R.L » figure en pied de page. Nous en tirons un usage prudent : académique, non commercial, source citée, sans republication du catalogue en dehors du dépôt du projet.

## 2.2 Script de collecte (`src/01_scrape.py`)

Le site est construit sur PrestaShop et **rendu côté serveur** : prix et fiche technique sont présents dans le HTML. Nous l'avons vérifié avec un navigateur avant d'écrire le script. `requests` + `BeautifulSoup` suffisent donc ; Playwright aurait été plus lent et plus lourd pour le serveur.

Fonctionnement :

1. **robots.txt** lu au démarrage avec notre propre User-Agent, puis chaque URL vérifiée par `urllib.robotparser` avant d'être demandée. Si le fichier est illisible, la collecte s'arrête.
2. **Pagination** : `https://www.ultrapc.ma/19-pc-portables?page=N`, jusqu'à une page sans nouveau lien. Le total annoncé par le site (« Il y a N produits ») est lu pour le contrôle.
3. **Filtrage des liens** : chaque page de liste contient aussi des blocs « Nouveautés » ou « En promo » avec des PC de bureau, des enceintes ou des cartes mères. Nous ne gardons que les URL des rayons portables (`pc-portables-…`, `macbook-…`, `zone-apple`).
4. **Fiche produit** : chaque champ est cherché à plusieurs endroits (balises meta, JSON-LD schema.org, microdonnées, texte). La fiche technique est lue dans les paires `<dt>/<dd>`. Un champ absent vaut `None` au lieu de faire planter le script.
5. **Politesse et légalité** : User-Agent `LaptopStudyBot/1.0 (projet academique Data Engineering, non commercial; contact: moraleschaimae@gmail.com)` ; **1,5 seconde entre deux requêtes** ; 3 essais en cas d'erreur réseau ou serveur ; page 404 ignorée ; **arrêt immédiat** en cas de réponse 403, de 429 ou de CAPTCHA, sans aucun contournement.
6. **Données personnelles** : aucune (pas d'avis clients, pas de nom). Conforme à la loi 09-08 (CNDP).

## 2.3 Données brutes datées

Le résultat est enregistré dans `data/raw/laptops_raw_2026-12-20.csv`. Le script **refuse d'écraser** un fichier existant, et le nettoyage écrit dans un autre dossier (`data/clean/`). Le brut reste donc la trace fidèle de ce que le site affichait ce jour-là.

## 2.4 Contrôle de collecte

| Contrôle | Résultat |
|---------------------------------|-----------------------------------------------|
| Lignes obtenues / annoncées par le site | **607 / 609** (2 fiches illisibles ou retirées entre la lecture de la liste et celle de la fiche) |
| Colonnes | 43, dont 32 champs de fiche technique |
| Doublons (même URL ; même nom et même prix) | 0 ; 0 |
| Prix présent | 100 % |
| État renseigné | 598 / 607 (9 manquants, traités comme « Neuf », valeur par défaut du site) |
| Disponibilité le jour de la collecte | 594 en rupture, 9 sur commande, 4 en stock |
| Rayons | 271 gamer, 188 multimédia, 141 portables (rayon général), 7 Apple |

**Observation importante :** les fiches techniques ne sont **pas homogènes**. Le même concept apparaît sous plusieurs noms (« Type de Processeur » / « Processeur » / « Type de processeur » ; « Ecran » / « Taille d'écran » + « Résolution d'écran » ; « SSD » / « Stockage (SSD) » / « Capacité de disque »). Le nettoyage regroupe ces variantes. Quand une spec manque dans la fiche, elle est cherchée dans le titre du produit, qui contient presque toujours CPU, RAM, stockage et carte graphique.

Le jeu final compte **607 lignes et 31 variables, dont 10 numériques d'analyse et 6 catégorielles** (plus 6 variables créées) : les exigences de l'énoncé (100 lignes, 8 variables, 4 numériques, 1 catégorielle) sont largement dépassées.


# 3. Exploration et visualisation

## 3.1 Description du jeu de données

**Dimensions :** 607 laptops × 31 variables après nettoyage. La signification et le type de chaque variable sont listés dans `outputs/description_variables.csv`.

**Statistiques descriptives des variables numériques :**

| Variable | Moyenne | Écart-type | Min | Médiane | Max | Asymétrie |
|---------------------|---------|-------------|--------|---------|--------|------------|
| Prix (MAD) | 11 689 | 9 086 | 1 500 | 8 999 | 64 499 | **1,98** |
| Gamme CPU (1-5) | 3,7 | 0,7 | 1 | 4 | 5 | −0,04 |
| Génération CPU | 10,6 | 2,8 | 1 | 11 | 16 | −0,92 |
| RAM (Go) | 18,3 | 9,7 | 4 | 16 | 128 | **3,77** |
| Stockage (Go) | 643 | 395 | 128 | 512 | 2 048 | 1,69 |
| Écran (pouces) | 15,0 | 1,2 | 12,2 | 15,6 | 18,0 | 0,01 |
| Définition (Mpx) | 2,5 | 1,1 | 1,0 | 2,1 | 8,3 | 2,68 |
| Fréquence (Hz) | 108 | 59 | 60 | 60 | 300 | 0,97 |
| VRAM dédiée (Go) | 3,4 | 4,3 | 0 | 0 | 24 | 1,17 |
| Garantie (mois) | 8,4 | 5,3 | 3 | 12 | 24 | 0,60 |

**Variables catégorielles :** 19 marques, dominées par MSI (150), HP (127), Lenovo (96), Asus (89) et Dell (73). État : 356 neufs, 244 d'occasion, 7 reconditionnés. Rayon : 277 multimédia, 271 gamer, 59 professionnel.

## 3.2 Graphiques

Chaque graphique répond à une question ; son titre énonce la réponse.

**Q1 — Comment les prix sont-ils distribués ?** (distribution)

![Distribution des prix, en valeur et en log](figures/fig1_distribution_prix.png){width=72%}

La distribution est très asymétrique à droite (asymétrie 1,98) : beaucoup de machines entre 3 000 et 15 000 MAD, et une longue traîne jusqu'à 64 499 MAD. En logarithme, elle devient presque symétrique. **Nous travaillerons donc avec log(prix).**

**Q2 — Les marques pratiquent-elles des prix différents ?** (comparaison de groupes)

![Prix par marque](figures/fig2_prix_par_marque.png){width=62%}

Oui, fortement : la médiane va d'environ 5 000 MAD (HP, très présent en occasion) à près de 40 000 MAD (Razer). Une partie de l'écart vient de la gamme vendue (beaucoup de MSI et de Razer sont des machines de jeu), pas seulement de la marque.

**Q3 — Plus de RAM coûte-t-il plus cher ?** (relation entre deux variables)

![RAM et prix, par état](figures/fig3_ram_vs_prix.png){width=58%}

Oui (ρ de Spearman = 0,55), mais la RAM n'explique pas tout : à 16 Go, les prix vont de 2 500 à plus de 25 000 MAD. On voit aussi deux nuages par palier de RAM : les **machines d'occasion** (orange) sont nettement moins chères que les neuves (bleu) à RAM égale.

**Q4 — Quelles caractéristiques vont ensemble ?** (matrice de corrélation)

![Matrice des corrélations de Spearman](figures/fig4_correlations.png){width=62%}

Le prix est d'abord lié à la mémoire vidéo (0,85), à la fréquence d'affichage (0,81) et à la garantie (0,76). Ces trois variables sont aussi très liées entre elles (VRAM–fréquence : 0,93) : elles décrivent ensemble le profil « PC gamer neuf ». Toutes les corrélations sont positives : une seule dimension « gamme » domine, ce qui annonce une ACP avec un premier axe fort.

**Q5 — Combien coûte l'occasion par rapport au neuf ?** (comparaison de groupes)

![Prix médian par état](figures/fig5_prix_par_etat.png){width=48%}

Le prix médian d'un portable d'occasion (5 190 MAD) représente un peu plus du tiers de celui d'un neuf (13 790 MAD). Les 7 reconditionnés sont trop peu nombreux pour conclure seuls.

**Q6 — Quels laptops donnent le plus de performances pour leur prix ?** (question métier)

![Score de performance selon le prix, avec frontière d'efficacité](figures/fig6_score_vs_prix.png){width=72%}

Chaque point est un laptop ; la ligne noire est la **frontière d'efficacité** : pour chaque prix, le meilleur score disponible à ce prix ou moins. Les modèles sur la frontière sont les meilleurs rapports. Au-dessous de 6 000 MAD, la frontière est tenue par des machines professionnelles d'occasion (Dell Precision, Toshiba Protégé, Lenovo ThinkPad) ; au-dessus, par des gamers neufs (Lenovo LOQ et Legion, Gigabyte G6).

## 3.3 Trois constats qui orientent la suite

1. **Le prix est très asymétrique** (médiane 8 999 MAD, maximum 64 499 MAD) : nous utiliserons log(prix) pour l'ACP, la sélection de variables et le score de recommandation.
2. **Les caractéristiques sont fortement corrélées entre elles** (VRAM, fréquence et garantie dépassent 0,75 avec le prix et entre elles) : il y a de la redondance, d'où l'intérêt d'une sélection de variables et d'une ACP.
3. **L'état change tout** : à specs comparables, l'occasion coûte beaucoup moins cher. L'état doit rester un **filtre** de la simulation, pour qu'un acheteur qui exige du neuf ou une longue garantie ne se voie pas recommander une occasion.


# 4. Nettoyage

Le nettoyage est fait par `src/02_clean.py` (fonctions partagées dans `src/laptops_lib.py`, également utilisées par l'application, pour que rapport et application appliquent exactement les mêmes règles).

## 4.1 Correction des formats

| Problème | Exemple brut | Correction |
|--------------------------|---------------------------|---------------------------|
| Nombres écrits en texte, séparateurs français | « 16 499,00 MAD » | 16499.0 (fonction `to_number`, gère « 1.299,50 » et « 1,299.50 ») |
| Unités hétérogènes | « 1To », « 512 Go », « 512GB SSD + 1To HDD » | stockage total en Go : 1024, 512, 1536 |
| RAM avec type | « 16 Go DDR5 », « 2x8GB DDR4 », « 32 Go » | 16 Go et type DDR5 |
| Écran | « 16" (1920x1200) », « 14″ 2.8K OLED » | 16,0 pouces et 2,30 Mpx ; 14,0 pouces et 4,93 Mpx |
| Processeur | « Intel Core i7-13620H (6 Performance-Cores …) », « ULTRA 7-258V », « AMD R7 6800H » | marque, gamme ordinale (1 à 5), génération |
| Tirets et symboles Unicode | « i7-13650HX » (tiret insécable), « Ryzen™ » | normalisés avant lecture |
| Catégories écrites de plusieurs façons | « Hewlett-Packard », « HP », « hp » | « HP » (table de correspondance) |
| État | « État Neuf », « État Utilisé » | Neuf, Occasion, Reconditionné |
| Garantie | « 12 Mois », « 1 an », « 3 mois » | 12, 12, 3 (mois) |
| Espaces multiples, retours à la ligne, espaces insécables | « 16  Go (retour) DDR5 » | un seul espace |
| Doublons | — | 0 doublon d'URL, 0 doublon nom + prix |

Deux pièges réels, détectés sur les données et corrigés (avec un test automatique dans `tests/test_parsing.py`) :

- des processeurs **AMD** étaient d'abord classés « Intel » parce que leur libellé contenait « Octo-**Core** » ;
- un « Intel Core **m5**-6Y57 » (2015) était pris pour une puce **Apple M5**.

**Erreurs corrigées dès la lecture** (transformées en valeurs manquantes) : prix hors de [500 ; 200 000] MAD, RAM hors de [2 ; 128] Go, diagonale hors de [10 ; 19] pouces, « ancien prix » inférieur ou égal au prix (ce n'est pas une remise).

## 4.2 Valeurs manquantes

**Comptage, y compris les manquants cachés.** Nous cherchons les NaN, mais aussi les valeurs « - », « N/A », « 0 », « nc » ou chaîne vide (`outputs/manquants_bruts.csv`). Dans le brut, les colonnes de fiche technique sont très creuses parce que chaque champ n'existe que sous un des noms possibles (par exemple « ft_Processeur » est vide à 75 %). Après regroupement des variantes et récupération dans le titre, il reste :

| Variable | Manquants | Mécanisme probable | Argument |
|------------|-------|--------------|-----------------------------------------------|
| Autonomie | 97,9 % | MNAR | Publiée surtout quand elle est flatteuse |
| Poids | 96,0 % | MNAR | Cité surtout pour les machines légères ou les gamers lourds |
| Ancien prix | 26,7 % | structurel | Absent quand il n'y a pas de promotion : ce n'est pas un vrai manquant |
| Garantie | 8,1 % | **MAR** | Prix médian 4 590 MAD si manquante, 9 895 si présente (Mann-Whitney p < 0,001) : manque surtout sur l'occasion |
| Définition (Mpx) | 4,8 % | **MAR** | Manque surtout sur des machines chères (p = 0,008) |
| VRAM | 3,6 % | **MAR** | p = 0,04 |
| Génération CPU | 3,3 % | MCAR plausible | Pas de différence de prix (p = 0,92) |
| Fréquence, écran | ≤ 1,3 % | MCAR plausible | p > 0,2 |

Le test compare, pour chaque variable, le prix des lignes où elle manque à celui des lignes où elle est présente : une différence significative montre que le manque dépend d'une variable observée (MAR), ce qui exclut le MCAR. Le MNAR ne peut pas se prouver avec les données ; il s'argumente.

**Comparaison de trois traitements** sur les 9 variables numériques de caractéristiques (`outputs/comparaison_imputation.csv`) :

| Traitement | Lignes restantes | Effet sur la distribution |
|---------------------------------|------------|-----------------------------------|
| Suppression des lignes incomplètes | **489 / 607 (−19 %)** | Biais : l'écart-type de la RAM passe de 9,7 à 7,7 Go, car les lignes supprimées ne sont pas tirées au hasard (MAR) |
| Médiane | 607 | Crée un pic artificiel à la médiane (garantie : 12 mois sur-représentés) |
| **kNN (k = 5, sur variables standardisées + log du prix)** | 607 | Garde la forme de la distribution ; écarts-types conservés (garantie 5,25 contre 5,27 observé) |

![Effet de l'imputation par médiane et par kNN](figures/fig_imputation.png){width=72%}

**Décision :** imputation **kNN** pour les caractéristiques numériques. Elle exploite le lien entre prix et specs (cohérent avec un mécanisme MAR) et ne déforme pas les distributions. Imputation par le **mode** pour les rares manquants catégoriels (type de RAM, OS). **Poids et autonomie ne sont pas imputés** : avec plus de 95 % de manquants, on inventerait beaucoup plus qu'on n'observe. Ils restent dans le fichier mais sortent de l'analyse et du score (voir Limites).

## 4.3 Valeurs aberrantes

**Méthode 1 — règle de 1,5 × IQR** (`outputs/aberrants_resume.csv`) :

| Variable | Bornes | Valeurs hors bornes | Lecture |
|------|----------------|--------------|--------------------------------------------|
| Prix | [−8 774 ; 29 263] MAD | 29 | Machines de jeu haut de gamme (RTX 4090 / 5090) |
| Stockage | > 1 792 Go | 23 | Les modèles à 2 To : réels |
| Écran | [11,6 ; 18,0] | 0 | — |
| RAM | [16 ; 16] | 211 | **Règle inutilisable** : plus de la moitié des laptops ont exactement 16 Go, donc Q1 = Q3 et tout ce qui n'est pas 16 Go serait « aberrant » |

Ce dernier cas montre la limite de la règle IQR sur une variable discrète à paliers : elle sert pour le prix, pas pour la RAM.

**Méthode 2 — Isolation Forest** (multivariée, sur log(prix), log2(RAM), log2(stockage), gamme CPU, définition et VRAM, contamination 5 %) : **31 laptops atypiques**.

![Laptops atypiques selon Isolation Forest](figures/fig_aberrants.png){width=55%}

**Examen au cas par cas** (`outputs/aberrants.csv`) :

| Laptop | Prix | Pourquoi atypique | Diagnostic | Décision |
|----------------------------------|----|---------------|----------|----------------|
| Razer Blade 16, i9-13950HX, RTX 4090 | 64 499 | prix maximum | Cas rare réel | Conserver, log du prix |
| MSI Vector 18 HX, Ultra 9 275HX, RTX 5090 24 Go | 57 999 | VRAM et prix extrêmes | Cas rare réel | Conserver |
| MSI Titan 18 HX, i9-14900HX, 64 Go | 47 999 | RAM 64 Go + RTX 4090 | Cas rare réel | Conserver |
| Lenovo IdeaPad 3, Celeron N4020, 4 Go | 2 399 | bas de gamme + 1 To | Cas rare réel | Conserver |
| Lenovo ThinkPad T450, i5-5300U (occasion) | 1 999 | très ancien | Cas rare réel | Conserver |
| Alurin, i3-10110U (occasion) | 1 500 | prix minimum | Cas rare réel | Conserver |

Pour repérer une **erreur**, nous cherchons une incohérence interne : une carte graphique d'au moins 6 Go vendue moins de 4 000 MAD, ou un laptop sous 1 500 MAD. **Aucun cas** de ce type : les 31 atypiques sont des machines réelles aux deux extrêmes de la gamme. Nous les **conservons** : les retirer ferait disparaître précisément les très bonnes affaires et les très hauts de gamme qu'un acheteur veut voir. Leur influence est limitée par le **logarithme du prix**. L'application propose en option la winsorisation (5 %-95 %) ou la suppression par Isolation Forest, pour comparer.

## 4.4 Bilan avant / après

| Indicateur | Avant | Après |
|-------------------------------------|----|--------------------------------------|
| Lignes | 607 | 607 |
| Doublons | 0 | 0 |
| Valeurs manquantes (9 caractéristiques numériques) | 133 | 0 |
| Valeurs aberrantes détectées (IQR prix / Isolation Forest) | 29 / 31 | conservées (cas réels) |
| Erreurs retirées | — | 0 (les valeurs impossibles avaient été mises à manquant puis imputées) |


# 5. Transformations, sélection et réduction

Script : `src/04_transform_reduce.py`.

## 5.1 Variables créées

| Variable | Définition | Utilité pour la question |
|---------------|---------------------------------|---------------------------------|
| `score_performance` (0-100) | Somme pondérée de 5 sous-scores normalisés : CPU 35 %, RAM 20 %, GPU 20 %, stockage 15 %, écran 10 % | Mesure les caractéristiques en un seul nombre |
| `rapport_score_prix` | score / (prix / 1 000) | **Points de performance par 1 000 MAD** : la réponse directe à la question |
| `prix_par_go_ram` | prix / RAM | Test de H1 |
| `remise_pct` | (ancien prix − prix) / ancien prix | Information pour l'acheteur |
| `classe_budget` | < 5 000, 5-8 000, 8-12 000, 12-18 000, > 18 000 MAD | Réponse par budget |
| `marque_premium` | Apple, Razer, Microsoft vs autres | Test de H2 |

**Construction du sous-score CPU.** Gamme (1 = Celeron… 5 = i9 / Ryzen 9 / HX) + 2,5 × génération normalisée par fabricant + 0,5 si série H / HX / HS. La génération pèse autant que la gamme parce qu'un i7-8550U de 2017 est bien plus lent qu'un i5-12450H récent : une première version du score, qui ne tenait presque pas compte de la génération, plaçait de vieux i7 trop haut. RAM et stockage entrent en **log2**, avec un rendement décroissant (passer de 8 à 16 Go apporte autant que de 16 à 32 Go).

Le score obtenu va de 10 à 93 (médiane 46).

## 5.2 Transformations et justifications

- **Logarithme** : prix (asymétrie 1,98), RAM et stockage (log2, car ils doublent par paliers).
- **Mise à l'échelle** : nous avons comparé quatre méthodes sur le prix (`outputs/echelles.csv`).

| | Brut | Min-Max | Standard | Robuste | Standard sur log |
|-----------|---------|-----------|-------------|-----------|-------------------------|
| Médiane | 8 999 | 0,12 | −0,30 | 0,00 | −0,01 |
| Maximum | 64 499 | 1,00 | **5,82** | 5,84 | 2,78 |

Min-Max écrase 75 % des laptops sous 0,21 à cause des quelques machines à plus de 40 000 MAD ; la standardisation brute laisse un maximum à 5,8 écarts-types. **Choix : standardisation après logarithme** (médiane ≈ 0, maximum 2,8). C'est aussi ce qu'exige une ACP normée.

- **Encodage** : gamme CPU en **ordinal** (l'ordre a un sens) ; rayon, état et OS en **one-hot** (peu de modalités, pas d'ordre) ; marque en **fréquence** (19 modalités : une colonne au lieu de 18).

## 5.3 Sélection de variables

1. **Variables constantes** (variance < 0,001) : aucune.
2. **Variables redondantes** (corrélation de Pearson > 0,9 sur les variables transformées) : aucune. La paire VRAM–fréquence atteint 0,93 en Spearman mais reste sous le seuil en Pearson : nous gardons les deux, qui décrivent des choses différentes pour l'acheteur.
3. **Méthodes avec cible** (cible : log du prix) : **Lasso** (méthode intégrée, R² = 0,91) et **forêt aléatoire** (importance des variables).

| Variable | Coefficient Lasso | Importance forêt | Retenue |
|------------------------------|----------------------------|-------------|---------|
| Fréquence (Hz) | 0,037 | **0,381** | oui |
| VRAM (Go) | **0,165** | **0,314** | oui |
| Génération CPU | 0,102 | 0,075 | oui |
| Gamme CPU | 0,150 | 0,054 | oui |
| log2 stockage | 0,088 | 0,053 | oui |
| log2 RAM | 0,091 | 0,044 | oui |
| Garantie | 0,011 | 0,027 | oui |
| Définition (Mpx) | 0,032 | 0,023 | oui |
| État occasion | −0,154 | 0,007 | non (forêt) |
| Marque (fréquence), écran, OS, rayon | faible ou nul (sauf macOS : 0,09) | < 0,01 | non |

Une variable est retenue si les deux méthodes la jugent utile : **8 variables sur 17** suffisent à expliquer 91 % de la variance du log du prix. Point notable : le Lasso donne un coefficient fort et négatif à l'état « occasion » (−0,15) alors que la forêt l'ignore, parce que la garantie (3 mois en occasion) porte déjà cette information pour elle.

## 5.4 ACP normée

ACP sur les 9 caractéristiques transformées et log(prix), toutes standardisées.

| Axe | Valeur propre | Variance | Cumul |
|-------------|----------------------------|-----------------|----------------------|
| F1 | 5,65 | 56,4 % | 56,4 % |
| F2 | 1,28 | 12,7 % | **69,2 %** |
| F3 | 0,79 | 7,9 % | 77,1 % |

![Éboulis des valeurs propres](figures/fig7_acp_eboulis.png){width=45%}

**Nombre d'axes retenu : 2**, selon le critère de Kaiser (seules F1 et F2 ont une valeur propre supérieure à 1). Le coude de l'éboulis est net après F1, et le premier plan conserve 69 % de l'information.

![Cercle des corrélations](figures/fig9_acp_cercle.png){width=50%}

**Sens des axes :**

- **F1 (56 %) = « puissance et prix »**. Toutes les variables y sont corrélées positivement, en tête log(prix) (0,95), la VRAM (0,90), la fréquence (0,86) et le stockage (0,81). Un laptop à droite est puissant et cher ; à gauche, modeste et bon marché.
- **F2 (13 %) oppose deux façons d'être haut de gamme** : en haut, la RAM (0,54) et la définition d'écran (0,58), typiques des ultraportables et des machines professionnelles à écran 4K ou 2,8K ; en bas, la grande diagonale (−0,40) et la garantie (−0,46), typiques des gamers neufs de 16 à 18 pouces. Le prix (0,03) ne joue presque pas sur F2.

![Individus sur le premier plan](figures/fig8_acp_individus.png){width=72%}

Les gamers sont à droite et un peu sous l'axe (F1 moyen 2,1 ; F2 −0,5) ; les multimédia (−1,7 ; 0,3) et les professionnels (−1,6 ; 0,9) à gauche et en haut.

**Qualité de représentation (cos²) des individus commentés** :

| Laptop | F1 | F2 | cos² (plan F1×F2) |
|--------------------------------------------------|------|------|------------------|
| MSI Vector 18 HX (RTX 5090) | 7,04 | −0,16 | 0,87 |
| Razer Blade 18 (RTX 4090, 4K) | 6,95 | 2,23 | 0,80 |
| HP Elite X2 1012 (Core m5, occasion) | −4,53 | −0,79 | 0,74 |
| Alurin i3-10110U (occasion) | −4,40 | −1,14 | 0,83 |
| Lenovo ThinkPad T580 (32 Go, écran 4K, occasion) | 1,09 | 4,45 | 0,57 |
| Lenovo IdeaPad 3 (Celeron) | −2,86 | −2,86 | 0,52 |

Tous ont un cos² supérieur à 0,5 : ils sont bien représentés sur le plan et leur position peut être interprétée. Le ThinkPad T580 illustre F2 : une machine d'occasion bon marché mais très dotée en RAM et en définition d'écran, donc tout en haut du plan.

## 5.5 Sélection ou ACP ?

| | Sélection (8 variables) | ACP (2 axes) |
|------------|---------------------------------|-----------------------------------|
| Ce qu'on garde | 8 variables d'origine, 91 % du log(prix) expliqué | 69 % de l'information de 10 variables |
| Lisibilité | **Excellente** : « la VRAM compte », un acheteur comprend | Plus faible : « F1 = 0,90 × VRAM + … » demande une explication |
| Ce qu'on perd | Les variables écartées (marque, OS, rayon) | 31 % de l'information, et le lien direct avec une caractéristique précise |
| Usage dans le projet | Score et application | Visualisation, compréhension de la structure, test en ML |

Pour un décideur non spécialiste, la **sélection** est préférable : elle garde des critères qu'il connaît. L'ACP sert à **montrer** qu'une seule dimension domine le marché, et à placer chaque laptop sur une carte.

**Réponse provisoire.** Le meilleur rapport performance/prix dépend du budget :

| Budget | Meilleur rapport score/prix | Prix | Score | Pts / 1 000 MAD | État |
|----------|------------------------------------------|-----|-----|------------|------|
| < 5 000 MAD | Toshiba Protégé X30-E, i7-8550U, 32 Go, 1 To | 3 790 | 46 | 12,2 | Occasion |
| 5-8 000 MAD | Lenovo ThinkPad T580, i7-8650U, 32 Go, 1 To, MX150, 4K | 5 900 | 59 | 10,0 | Occasion |
| 8-12 000 MAD | Lenovo LOQ 15IAX9E, i5-12450HX, 16 Go, RTX 2050 | 8 299 | 64 | 7,7 | Neuf |
| 12-18 000 MAD | Lenovo Legion 7 16IRX9, i7-14650HX, RTX 4050 | 14 990 | 76 | 5,1 | Neuf |
| > 18 000 MAD | Asus ROG Strix G16, i7-13650HX, 32 Go, RTX 4060 | 18 499 | 76 | 4,1 | Neuf |

Rapport médian par classe : 7,3 → 5,6 → 5,1 → 4,2 → 2,9 points / 1 000 MAD.


# 6. Application Streamlit

Lancement : `streamlit run app/streamlit_app.py`. La barre latérale donne la navigation, le choix de la source de données, les filtres et les poids. La source et la date de collecte sont rappelées en haut de chaque page.

| Page | Fonction de l'énoncé | Ce que fait l'utilisateur |
|---------------|----------------|------------------------------------------------|
| **Données** | 6.1 | Charge le jeu collecté ou importe un CSV (brut ou propre) ; voit les dimensions, les 20 premières lignes et la part de valeurs manquantes par colonne, calculée sur le jeu affiché ou sur le fichier brut daté |
| **Exploration** | 6.2 | Filtre par marque, état, rayon et plage de prix ; les 5 graphiques (distribution, boîtes par marque, RAM–prix, corrélations, score–prix) suivent les filtres |
| **Préparation** | 6.3 | Choisit le traitement des manquants (kNN, médiane, suppression), des aberrants (conserver, winsoriser, Isolation Forest) et la mise à l'échelle (aucune, standard, Min-Max, robuste) ; compare l'histogramme et les statistiques avant / après ; exporte en CSV |
| **Réduction (ACP)** | 6.4 | Choisit les variables et les axes ; voit la variance expliquée, le plan des individus (survol = nom du laptop) et le cercle des corrélations |
| **Simulation** | 6.5 | Règle 6 poids (prix, processeur, RAM, stockage, carte graphique, écran), un budget maximum, les états acceptés, une RAM minimale et « seulement en stock » ; voit les indicateurs clés, le top 10, la réponse en langage simple et les limites ; exporte en CSV |
| **Prédiction** | Bonus B.6 | Saisit une configuration et un prix ; obtient le prix attendu, l'écart et la probabilité « bonne affaire » |

**Score de recommandation.** Chaque critère est ramené entre 0 et 1 sur tout le catalogue (le prix en log, et inversé : moins cher = mieux), puis pondéré par les poids de l'utilisateur. La normalisation sur tout le catalogue rend les scores comparables d'un filtre à l'autre. L'explication affichée (« il arrive en tête surtout grâce à… ») désigne le critère qui rapporte réellement le plus de points au gagnant, et non simplement celui qui a le plus gros poids.

**La réponse change avec les paramètres** (poids par défaut : prix 6, processeur 5, RAM 4, stockage 3, carte graphique 2, écran 2) :

| Budget maximum | Recommandation | Prix | État |
|-------------|-------------------------------------------------------|-----|-------|
| 6 000 MAD | Lenovo ThinkPad T580, i7-8650U, 32 Go, 1 To | 5 900 | Occasion |
| 10 000 MAD | Lenovo ThinkPad T580 (2e : Gigabyte G6, i7-13620H, RTX 4060) | 5 900 | Occasion |
| 15 000 MAD | Lenovo Legion 7 16IRX9, i7-14650HX, RTX 4050 | 14 990 | Neuf |

À 10 000 MAD, si l'utilisateur ne retient que l'état « Neuf », la recommandation devient le Lenovo LOQ 15IAX9E (i5-12450HX, RTX 2050, 8 299 MAD). S'il porte le poids de la carte graphique à 8, c'est le Gigabyte G6 reconditionné (i7-13620H, RTX 4060, 9 999 MAD).

**Robustesse (6.6).** Fichier illisible, colonne obligatoire absente, fichier sans prix exploitable, filtre sans résultat, poids tous à zéro ou modèle ML absent : chaque cas affiche un message explicatif au lieu d'une erreur Python. Chaque page a été testée automatiquement (module `streamlit.testing`).

![Les six pages de l'application sur les données du 20/12/2026 : Données, Exploration, Préparation (effet de l'imputation kNN sur la garantie), Réduction (ACP), Simulation (budget 10 000 MAD), Prédiction](figures/fig_app_captures.png){width=100%}

# 7. Réponse à la question métier

## 7.1 Les hypothèses

| Hypothèse | Résultat | Verdict |
|---------------------------|---------------------------|---------------------------|
| **H1** — Le prix par Go de RAM baisse quand le prix monte | ρ de Spearman = **+0,81** (p < 0,001) : il **augmente** | **Rejetée.** Dans un laptop cher, on ne paie pas la RAM : on paie la carte graphique, l'écran rapide et le processeur. Le Go de RAM y coûte donc plus cher. |
| **H2** — Les marques premium ont un moins bon rapport score/prix | Médiane 3,0 points / 1 000 MAD (premium, n = 23) contre 5,0 (autres) ; Mann-Whitney p < 0,001 | **Confirmée**, avec prudence (seulement 23 machines premium) |
| **H3** — L'occasion a un meilleur rapport, au prix d'un CPU plus ancien | 6,3 contre 4,2 points / 1 000 MAD (p < 0,001) ; génération médiane du CPU 10 contre 12 ; garantie médiane 3 mois contre 12 | **Confirmée**, y compris la contrepartie |

## 7.2 La réponse, en langage simple

> **Le meilleur rapport prix / caractéristiques dépend surtout de votre budget et de votre tolérance à l'occasion.**
>
> - **Moins de 8 000 MAD :** un **PC professionnel d'occasion** (ThinkPad, Latitude, EliteBook, Protégé) donne le plus de performances par dirham : le plus souvent 16 Go de RAM et un processeur i5 ou i7, pour 3 800 à 6 600 MAD (la moitié centrale des prix d'occasion). En échange : un processeur de 5 à 8 ans et 3 mois de garantie.
> - **Entre 8 000 et 15 000 MAD, en neuf :** les **gamers d'entrée et de milieu de gamme** (Lenovo LOQ et Legion, MSI Thin, Gigabyte G6, Asus TUF) offrent la meilleure puissance pour le prix : processeur série H récent, carte graphique dédiée, 12 mois de garantie.
> - **Au-delà de 18 000 MAD :** chaque dirham achète beaucoup moins de performance (2,9 points / 1 000 MAD, contre 7,3 sous 5 000 MAD). Ce budget ne se justifie que pour un besoin précis (jeu exigeant, 3D, montage vidéo).
> - **Les marques premium** (Apple, Razer, Microsoft) coûtent en moyenne 40 % de performance par dirham en moins : on paie aussi le design, la finition ou l'écosystème.

Pour un **service achats** qui équipe une équipe en bureautique, la recommandation est donc : **des portables professionnels d'occasion à 16 Go de RAM** si une garantie courte est acceptable ; sinon, des neufs d'entrée de gamme filtrés dans l'application par « État : Neuf » et « RAM minimum : 16 Go ».

# 8. Limites

- **Un seul vendeur, une seule date.** Les prix d'Ultrapc au 20 décembre 2026 ne représentent pas tout le marché marocain, et ils changent (promotions).
- **594 laptops sur 607 étaient en rupture de stock** le jour de la collecte. Le site affiche encore leur prix, mais ils ne sont pas forcément achetables. L'application propose un filtre « seulement en stock » (13 modèles).
- **Le score est une construction.** Gamme et génération du CPU approchent la puissance réelle sans la mesurer : un benchmark (PassMark, Geekbench) serait plus juste mais demanderait une autre source. Les poids par défaut sont un choix ; c'est pour cela que l'application les rend modifiables.
- **Autonomie, poids, qualité d'écran et de fabrication** sont absents du score : ils ne sont presque jamais publiés (plus de 95 % de manquants).
- **Occasion :** l'état réel (batterie, usure) n'est pas connu, et la garantie est de 3 mois.
- **Reconditionnés :** seulement 7 machines, trop peu pour une conclusion séparée.
- **Imputation :** 133 valeurs de caractéristiques (moins de 3 % des cases) ont été estimées par kNN.


# 9. Bonus — Modèle d'apprentissage automatique

Script : `src/05_model_bonus.py`.

## B.1 Cible

**« Bonne affaire » = 1 si le prix réel est inférieur au prix attendu pour les caractéristiques.** Le prix attendu vient d'une régression dite hédonique, log(prix) ~ gamme et génération CPU, log2 RAM, log2 stockage, VRAM, définition, diagonale, ajustée **sur l'apprentissage seulement** (R² = 0,86). La cible est équilibrée : 48 % de bonnes affaires en apprentissage, 45 % en test.

**Variables retirées** parce qu'elles donnent directement la réponse : prix, ancien prix, remise, score de performance, rapport score/prix, prix par Go de RAM. La question posée au modèle devient : *sans voir le prix, peut-on dire, d'après la marque, l'état, le rayon, l'OS, la garantie et les caractéristiques, si une offre sera bien placée ?* C'est une façon de tester H2 et H3 par l'apprentissage.

## B.2 Protocole sans fuite de données

1. Séparation **80 / 20 stratifiée** (485 / 122) **avant** tout ajustement. La cible n'existe qu'après la régression hédonique, elle-même ajustée sur l'apprentissage : la stratification porte donc sur le croisement rayon × état, qui structure fortement les prix (les strates de moins de 5 laptops sont regroupées).
2. Imputation (médiane / mode), standardisation, encodage one-hot, sélection de variables et ACP sont placés **dans un pipeline scikit-learn** : ils sont ajustés sur l'apprentissage seul, et refaits dans chaque pli de la validation croisée.

## B.3-B.4 Modèles et résultats

Trois modèles (régression logistique, arbre de décision de profondeur 4, KNN avec k = 7) sont comparés à une **référence naïve** qui prédit toujours la classe majoritaire. Nous utilisons le **F1 macro** (moyenne des F1 des deux classes) : le F1 de la seule classe « 1 » avantagerait à tort une référence qui prédirait toujours « bonne affaire », avec un rappel de 100 %.

| Données | Modèle | F1 macro (CV 5 plis) | Précision (test) | Rappel (test) | F1 macro (test) |
|-------------|---------------------|--------------|-----------|---------|-----------|
| Toutes | Référence (classe majoritaire) | 0,34 | — | 0,00 | 0,35 |
| Toutes | **Régression logistique** | **0,75** | 0,75 | 0,87 | **0,81** |
| Toutes | Arbre de décision | 0,72 | 0,82 | 0,75 | 0,81 |
| Toutes | KNN | 0,72 | 0,69 | 0,82 | 0,75 |
| Sélection (8 var.) | Régression logistique | 0,70 | 0,75 | 0,76 | 0,78 |
| Sélection | Arbre de décision | 0,73 | 0,81 | 0,69 | 0,78 |
| Sélection | KNN | 0,74 | 0,80 | 0,85 | 0,84 |
| ACP (5 axes) | Régression logistique | 0,68 | 0,69 | 0,78 | 0,75 |
| ACP | Arbre de décision | 0,71 | 0,75 | 0,78 | 0,79 |
| ACP | KNN | 0,73 | 0,73 | 0,73 | 0,76 |

**Modèle retenu** (choisi sur la validation croisée, jamais sur le test) : **régression logistique sur toutes les variables**. Matrice de confusion sur le test :

| | Prédit 0 | Prédit 1 |
|-------------------------------|-------------------------|-------------------------|
| **Réel 0** | 51 | 16 |
| **Réel 1** | 7 | 48 |

Le modèle retrouve 87 % des bonnes affaires (rappel). Quand il en annonce une, il a raison 3 fois sur 4 (précision 0,75). Il fait beaucoup mieux que la référence (F1 macro 0,81 contre 0,35).

## B.5 La réduction améliore-t-elle le modèle ?

![F1 macro en validation croisée par modèle et version des données](figures/fig10_ml_comparaison.png){width=58%}

**Non, pas de façon nette.** Le meilleur F1 en validation croisée est obtenu avec toutes les variables (0,75). La sélection fait légèrement mieux pour le KNN (0,74 contre 0,72), car le KNN souffre des dimensions inutiles qui brouillent les distances. L'ACP fait un peu moins bien pour tous les modèles, car ses axes résument les caractéristiques techniques, alors que l'information utile ici est dans **l'état, la garantie et la marque**, que l'ACP mélange au reste. Avec 607 lignes et une vingtaine de colonnes après encodage, le modèle ne souffre pas d'un excès de dimensions : la réduction n'a rien à corriger.

Le KNN sur variables sélectionnées obtient le meilleur F1 sur le test (0,84). Nous ne le retenons pas pour autant : choisir sur le test reviendrait à l'utiliser pour l'ajustement.

## B.6 Formulaire de prédiction

La page **Prédiction** de l'application demande une configuration (marque, état, rayon, OS, CPU, RAM, stockage, VRAM, écran, garantie) et un prix proposé. Elle affiche le **prix attendu** pour ces caractéristiques (régression hédonique), l'**écart** entre le prix proposé et ce prix attendu, et la **probabilité** que ce type d'offre soit une bonne affaire (classifieur).


# 10. Répartition du travail

| Membre | Parties principales | Fichiers |
|-----------|----------------------------------|----------------------------------|
| **Chaimae Elhajoui** | 1. Cadrage et hypothèses ; 2. Collecte, cadre légal (robots.txt, conditions, loi 09-08), contrôle de collecte ; 4. Nettoyage (formats, manquants, aberrants) ; rédaction des sections 1, 2, 4 et 8 | `01_scrape.py`, `02_clean.py`, `laptops_lib.py` (parsing), `tests/` |
| **Oussama Drif** | 3. Exploration et graphiques ; 5. Variables créées, transformations, sélection, ACP ; 6. Application Streamlit ; bonus ML ; rédaction des sections 3, 5, 6, 7 et 9 | `03_explore.py`, `04_transform_reduce.py`, `05_model_bonus.py`, `app/streamlit_app.py`, `laptops_lib.py` (score) |

Chaque membre a relu le code de l'autre et peut expliquer l'ensemble du projet : chaque script commence par un en-tête qui décrit ses entrées, ses sorties et ses choix, et chaque traitement est justifié en commentaire.

Installation et lancement : voir le `README.md` du dépôt.

**Source des données :** Ultrapc.ma, catégorie « PC Portables », https://www.ultrapc.ma/19-pc-portables, collecte du 20 décembre 2026.

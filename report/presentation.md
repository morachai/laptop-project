# Présentation — 10 diapositives, soutenance de 10 minutes

**Projet :** Quel ordinateur portable offre le meilleur rapport prix / caractéristiques ?
**Équipe :** Chaimae Elhajoui · Oussama Drif — Analyse des données, CI2 2026/2027, Pr. Mohamed LAZAAR

Pour chaque diapositive : le texte à afficher, le visuel à mettre, ce que dit l'orateur, et qui parle. Le temps total est d'environ 10 minutes, soit 1 minute par diapositive. Les figures se trouvent dans `report/figures/`.

---

## Diapo 1 — Titre *(Chaimae, 30 s)*

**À l'écran**
- Quel PC portable offre le meilleur rapport prix / caractéristiques ?
- 607 laptops collectés sur Ultrapc.ma, le 20 décembre 2026
- Chaimae Elhajoui · Oussama Drif — Pr. Mohamed LAZAAR

**Visuel :** `fig6_score_vs_prix.png` en fond, discret.

**À dire :** « Un étudiant ou le service achats d'une PME a un budget et doit choisir parmi des centaines de modèles aux fiches illisibles. Nous avons construit, du web jusqu'à une application, un outil qui lui dit quoi acheter. »

---

## Diapo 2 — La question et nos hypothèses *(Chaimae, 1 min)*

**À l'écran**
- **Qui :** un particulier ou un service achats au Maroc
- **Décision :** quel modèle acheter pour un budget et des priorités donnés
- **H1** — Le prix par Go de RAM baisse quand le prix monte
- **H2** — Les marques premium ont un moins bon rapport score/prix
- **H3** — L'occasion offre plus de performances par dirham, avec un CPU plus ancien

**À dire :** « Nous répondons par classe de budget, parce qu'un rapport "performance par dirham" brut favorise toujours la machine la moins chère, ce qui n'aide personne. »

---

## Diapo 3 — Collecte et cadre légal *(Chaimae, 1 min 15)*

**À l'écran**

| | |
|---|---|
| Source | Ultrapc.ma, 19 pages de liste + 607 fiches produit |
| Pourquoi ce site | robots.txt autorise les pages catégorie et produit ; Electroplanet interdit la pagination ; Jumia est trop hétérogène |
| Outil | requests + BeautifulSoup (site rendu côté serveur, pas besoin de Playwright) |
| Règles respectées | User-Agent avec contact, 1,5 s entre requêtes, aucune donnée personnelle (loi 09-08), arrêt si 403 / CAPTCHA |
| Résultat | 607 / 609 laptops, 43 colonnes, 0 doublon, fichier brut daté jamais modifié |

**À dire :** « Piège rencontré : chaque page de liste contient aussi des PC de bureau et des enceintes, dans des blocs "Nouveautés". On filtre les liens sur le rayon portables. »

---

## Diapo 4 — Ce que montrent les données *(Oussama, 1 min)*

**Visuels :** `fig1_distribution_prix.png` (moitié gauche) + `fig4_correlations.png` (moitié droite)

**À l'écran**
- Prix très asymétrique : médiane 8 999 MAD, maximum 64 499 MAD → on travaille en log
- Le prix suit d'abord la VRAM (ρ = 0,85) et la fréquence d'écran (0,81)
- Occasion : prix médian 5 190 MAD contre 13 790 MAD en neuf

**À dire :** « Toutes les corrélations sont positives : une seule dimension, la gamme, domine. Ça annonce l'ACP. »

---

## Diapo 5 — Nettoyage *(Chaimae, 1 min 15)*

**Visuel :** `fig_imputation.png`

**À l'écran**
- Formats : « 16 499,00 MAD » → 16499 ; « 1To » → 1024 Go ; « Hewlett-Packard » → HP
- Fiches hétérogènes : un même champ sous 3 noms → regroupés ; specs manquantes reprises du titre
- Manquants : garantie 8 % (MAR, liée au prix), poids et autonomie > 95 % (MNAR, non imputés)
- 3 traitements comparés : suppression (−19 % de lignes, biais), médiane (pic artificiel), **kNN retenu**
- Aberrants : IQR (29 prix) + Isolation Forest (31) → tous réels (RTX 5090, Celeron), conservés avec log(prix)

**À dire :** « L'IQR ne marche pas sur la RAM : la moitié des laptops ont exactement 16 Go, donc Q1 = Q3. On l'explique dans le rapport. »

---

## Diapo 6 — Score, sélection et ACP *(Oussama, 1 min 15)*

**Visuels :** `fig9_acp_cercle.png` + `fig8_acp_individus.png`

**À l'écran**
- Score de performance (0-100) : CPU 35 %, RAM 20 %, GPU 20 %, stockage 15 %, écran 10 %
- Sélection (Lasso + forêt) : 8 variables sur 17 expliquent 91 % du log du prix
- ACP : 2 axes, **69 %** de l'information
  - F1 (56 %) = puissance et prix
  - F2 (13 %) = RAM et définition (ultraportables) vs grand écran et garantie (gamers)

**À dire :** « Pour le décideur, on garde la sélection : "la VRAM compte" se comprend mieux que "F1 = 0,9 × VRAM + …". L'ACP sert à montrer la structure du marché. »

---

## Diapo 7 — La réponse *(Oussama, 1 min 15)*

**À l'écran**

| Budget | Meilleur rapport | Prix |
|---|---|---|
| < 8 000 MAD | PC pro **d'occasion** (ThinkPad T580, i7, 32 Go, 1 To) | 5 900 |
| 8-12 000 MAD | Lenovo LOQ 15 (i5-12450HX, RTX 2050), neuf | 8 299 |
| 12-18 000 MAD | Lenovo Legion 7 (i7-14650HX, RTX 4050), neuf | 14 990 |
| > 18 000 MAD | Asus ROG Strix G16 (i7-13650HX, RTX 4060), neuf | 18 499 |

- H1 **rejetée** : le Go de RAM coûte plus cher dans un laptop cher (ρ = +0,81)
- H2 **confirmée** : marques premium 3,0 points / 1 000 MAD contre 5,0
- H3 **confirmée** : occasion 6,3 contre 4,2 points / 1 000 MAD, mais CPU plus ancien et 3 mois de garantie

**À dire :** « Au-delà de 18 000 MAD, chaque dirham achète 2,5 fois moins de performance que sous 5 000 MAD. »

---

## Diapo 8 — Démonstration de l'application *(Oussama, 1 min 30)*

**Visuel :** capture de la page Simulation (ou démo en direct)

**À l'écran**
- 5 pages : Données, Exploration, Préparation, ACP, Simulation (+ Prédiction en bonus)
- L'utilisateur règle son budget, ses priorités et l'état accepté → le top 10 et la réponse changent
- Exemple : 10 000 MAD → ThinkPad T580 d'occasion ; « Neuf seulement » → Lenovo LOQ ; « GPU = 8 » → Gigabyte G6 RTX 4060
- Export CSV ; messages clairs si fichier illisible ou filtre vide

**À dire :** montrer en direct : changer le budget de 10 000 à 15 000 MAD, puis cocher seulement « Neuf ».

---

## Diapo 9 — Bonus ML *(Oussama, 45 s)*

**Visuel :** `fig10_ml_comparaison.png`

**À l'écran**
- Cible : « bonne affaire » = prix réel < prix attendu pour les specs (régression ajustée sur le train seul)
- Le modèle ne voit ni le prix ni le score
- Régression logistique : **F1 macro 0,81** (test) contre 0,35 pour la référence naïve
- Sélection et ACP n'améliorent pas : l'information utile est dans l'état, la garantie et la marque

---

## Diapo 10 — Limites et conclusion *(Chaimae, 45 s)*

**À l'écran**
- Un seul site, une seule date ; 594 modèles sur 607 en rupture de stock
- Score construit (gamme et génération du CPU, pas un benchmark) → poids modifiables dans l'application
- Autonomie et poids absents (non publiés)
- **Conclusion :** moins de 8 000 MAD → PC pro d'occasion ; 8 000 à 15 000 MAD → gamer d'entrée de gamme neuf ; au-delà, ne payer que pour un besoin précis

**À dire :** « Merci. Nous pouvons chacun expliquer n'importe quelle partie du code. »

---

## Résumé par membre

**Chaimae Elhajoui** — cadrage, collecte (scraping, robots.txt, cadre légal, contrôle de collecte), nettoyage (formats, valeurs manquantes, aberrants), limites. Diapos 1, 2, 3, 5 et 10.

**Oussama Drif** — exploration, score et variables créées, sélection, ACP, application Streamlit, bonus ML. Diapos 4, 6, 7, 8 et 9.

**Questions probables du jury, à préparer ensemble**
- Pourquoi kNN plutôt que MICE ? *(kNN respecte la forme des distributions et exploite le lien prix–specs ; MICE serait plus lourd pour moins de 3 % de cases manquantes.)*
- Pourquoi garder les aberrants ? *(Aucune incohérence interne : ce sont de vraies machines, et les retirer supprimerait les cas qui intéressent l'acheteur.)*
- Pourquoi le F1 macro ? *(Le F1 de la classe 1 donne 0,70 à une référence qui dit toujours « bonne affaire ».)*
- Pourquoi pas un benchmark CPU ? *(Ce serait une autre source à scraper, avec sa propre licence ; c'est la première amélioration proposée.)*

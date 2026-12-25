# Démo vidéo (5 minutes) — guide pas à pas

Suivez les étapes dans l'ordre. Chaque scène indique **ce que vous faites** (🖱️) et **ce que vous dites** (🎤). Les phrases à dire sont courtes : lisez-les tranquillement.

---

## A. Avant d'enregistrer (10 minutes, une seule fois)

1. **Lancez l'application.** Ouvrez le terminal dans le dossier du projet, puis tapez :
   ```
   .venv\Scripts\activate
   streamlit run app/streamlit_app.py
   ```
   Le navigateur s'ouvre sur l'application. **Ne fermez pas le terminal.**

2. **Préparez 2 onglets dans la même fenêtre du navigateur :**
   - **Onglet 1 :** le rapport. Faites glisser `report\rapport.pdf` dans le navigateur, puis allez à la **Figure 6** (« Score de performance selon le prix »).
   - **Onglet 2 :** l'application, sur la page **Données**.

3. **Agrandissez la fenêtre du navigateur** en plein écran (double-clic sur la barre du haut). Fermez les autres applications et coupez les notifications.

4. **Faites un essai de 10 secondes** (étape B) pour vérifier que votre voix s'entend.

---

## B. Comment enregistrer (Windows, rien à installer)

- Cliquez dans la fenêtre du navigateur, puis appuyez sur **Windows + Alt + R** : l'enregistrement démarre.
- Pour activer le micro : **Windows + Alt + M**.
- Pour arrêter : **Windows + Alt + R** à nouveau.
- La vidéo se trouve dans **C:\Users\HP\Videos\Captures**.

⚠️ Windows enregistre **seulement la fenêtre du navigateur**. C'est pour ça que tout se passe dans les 2 onglets : passez de l'un à l'autre en cliquant dessus.

Vous vous trompez ? Pas grave : arrêtez, et recommencez juste cette scène. Vous pouvez enregistrer plusieurs petites vidéos et les coller ensuite avec l'application **Clipchamp** (déjà installée sur Windows).

---

## C. Les 7 scènes

### Scène 1 — Le problème · 0:00 à 0:40
🖱️ Restez sur **l'onglet 1** (rapport, Figure 6).

🎤 « Vous avez 10 000 dirhams pour acheter un ordinateur portable. Sur un seul site marocain, il y a plus de 600 modèles. Lequel donne le plus pour votre argent ? C'est notre question. Sur ce graphique, chaque point est un laptop. La ligne noire relie les meilleurs choix à chaque prix. »

### Scène 2 — Les données · 0:40 à 1:20
🖱️ Cliquez sur **l'onglet 2** (application, page **Données**). Descendez doucement jusqu'à « Valeurs manquantes par colonne ».

🎤 « Nous avons collecté 607 laptops sur Ultrapc.ma, le 20 décembre 2026, avec un script Python. Nous avons respecté le fichier robots.txt du site, et nous n'avons collecté aucune donnée personnelle. Ici, on voit les données et les valeurs manquantes. »

### Scène 3 — Le nettoyage · 1:20 à 2:00
🖱️ Dans la barre de gauche, cliquez sur **Préparation**.
🖱️ Dans « Valeurs manquantes », choisissez **Suppression des lignes**. Montrez avec la souris la phrase « Lignes : … avant → … après », sous le tableau.
🖱️ Puis remettez **kNN (k = 5)**.

🎤 « Si on supprime les lignes incomplètes, on perd beaucoup de laptops. Nous avons choisi la méthode kNN : elle estime une valeur manquante à partir des laptops qui se ressemblent. »

### Scène 4 — Exploration et ACP · 2:00 à 2:40
🖱️ Cliquez sur **Exploration**. Dans le filtre **État**, choisissez **Occasion**, puis retirez-le.

🎤 « Un laptop d'occasion coûte en médiane 5 190 dirhams, contre 13 790 pour un neuf. »

🖱️ Cliquez sur **Réduction (ACP)**. Descendez jusqu'au cercle des corrélations.

🎤 « L'ACP montre qu'un seul axe résume plus de la moitié de l'information : la puissance et le prix. »

### Scène 5 — La simulation (le plus important) · 2:40 à 4:10
🖱️ Cliquez sur **Simulation**. Ne touchez à rien au début.

🎤 « Voici ce qu'utilise l'acheteur. Avec 10 000 dirhams, l'application recommande un Lenovo ThinkPad T580 d'occasion, à 5 900 dirhams, avec 32 Go de RAM. »

🖱️ Dans la barre de gauche, dans **État accepté**, retirez **Occasion** et **Reconditionné** (cliquez sur leurs petites croix).

🎤 « Si l'acheteur veut du neuf, la réponse change : un Lenovo LOQ à 8 299 dirhams. »

🖱️ Remettez **Occasion** et **Reconditionné**. Montez le curseur **Carte graphique** à **8**.

🎤 « S'il veut jouer, il donne plus d'importance à la carte graphique, et un PC gamer passe en tête. »

🖱️ Remettez **Carte graphique** à **2**. Changez **Budget maximum** de 10000 à **15000**.

🎤 « Avec 15 000 dirhams, c'est un Lenovo Legion 7 neuf. »

🖱️ Descendez jusqu'aux encadrés **Réponse** et **Limites**, puis passez la souris sur le bouton **Exporter en CSV**.

🎤 « L'application explique sa réponse en langage simple, montre ses limites, et permet d'exporter les résultats. »

### Scène 6 — Bonus : bonne affaire ? · 4:10 à 4:40
🖱️ Cliquez sur **Prédiction (bonus)**. Mettez **Prix proposé** à **6000**, puis cliquez sur **Évaluer**. Montrez les 3 chiffres qui apparaissent.

🎤 « En bonus, notre modèle calcule le prix normal pour ces caractéristiques, et dit si le prix proposé est une bonne affaire. »

### Scène 7 — Conclusion · 4:40 à 5:00
🖱️ Revenez sur **l'onglet 1** (rapport).

🎤 « En résumé : avec moins de 8 000 dirhams, prenez un PC professionnel d'occasion. Entre 8 000 et 15 000, un PC gamer neuf d'entrée de gamme. Au-delà, payez seulement si vous avez un besoin précis. Merci ! »

🖱️ Appuyez sur **Windows + Alt + R** pour arrêter.

---

## D. Après l'enregistrement

1. Regardez la vidéo une fois : le son est clair ? Elle dure environ 5 minutes ?
2. Renommez-la `demo_video.mp4`.
3. **Moins de 25 Mo :** ajoutez-la sur GitHub dans le dossier `report/` (Add file → Upload files).
   **Plus de 25 Mo :** mettez-la sur YouTube en « Non répertoriée » ou sur Google Drive (« Toute personne disposant du lien »), puis ajoutez le lien dans le README.

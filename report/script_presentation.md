# Script de la présentation (10 minutes)

**Chaimae** : diapos 1, 2, 3, 5 et 10 · **Oussama** : diapos 4, 6, 7, 8 et 9
Parlez lentement. Chaque diapo prend environ 1 minute.

---

## Diapo 1 — Titre · *Chaimae*

> Bonjour. Nous sommes Chaimae Elhajoui et Oussama Drif.
> Notre question est simple : **quel ordinateur portable offre le meilleur rapport entre le prix et les caractéristiques ?**
> Pour y répondre, nous avons analysé **607 laptops** vendus au Maroc.

## Diapo 2 — La question · *Chaimae*

> Imaginez un étudiant, ou le service achats d'une entreprise. Il a un budget et il doit choisir parmi des centaines de modèles. Les fiches techniques sont difficiles à comparer.
> Notre objectif : lui dire **quel modèle acheter**, selon son budget et ses priorités.
> Nous avons posé trois hypothèses :
> - **H1** : plus un laptop est cher, moins le Go de RAM coûte cher ;
> - **H2** : les marques premium, comme Apple ou Razer, ont un moins bon rapport qualité-prix ;
> - **H3** : l'occasion donne plus de performances pour le même prix.

## Diapo 3 — La collecte · *Chaimae*

> Nous avons collecté les données sur le site marocain **Ultrapc.ma**, par scraping, avec Python.
> D'abord, nous avons lu le fichier **robots.txt** : le site autorise la lecture des pages produits.
> Notre robot donne son nom et un email de contact, il attend 1,5 seconde entre chaque page, et il ne collecte **aucune donnée personnelle**.
> Résultat : **607 laptops sur 609**, sans doublon. Le fichier brut est daté et on ne le modifie jamais.

## Diapo 4 — Ce que montrent les données · *Oussama*

> Premier constat : le prix médian est de **8 999 dirhams**, mais certains laptops coûtent plus de 60 000. Les prix sont très déséquilibrés, donc nous utilisons le logarithme du prix.
> Deuxième constat : le prix dépend surtout de la **carte graphique** et de l'**écran rapide**.
> Troisième constat : un laptop d'occasion coûte en médiane **5 190 dirhams**, contre **13 790** pour un neuf.

## Diapo 5 — Le nettoyage · *Chaimae*

> Les données brutes étaient du texte : par exemple « 16 499,00 MAD » ou « 1To ». Nous les avons transformées en nombres.
> Pour les **valeurs manquantes**, nous avons comparé trois méthodes. Supprimer les lignes nous faisait perdre 19 % des laptops. La médiane déformait les données. Nous avons choisi le **kNN**, qui estime une valeur à partir des laptops les plus proches.
> Pour les **valeurs extrêmes**, nous avons utilisé deux méthodes. Elles étaient toutes réelles, par exemple des PC gamers très chers : nous les avons gardées.

## Diapo 6 — Score et ACP · *Oussama*

> Pour comparer les laptops, nous avons créé un **score de performance sur 100**. Il combine le processeur, la RAM, la carte graphique, le stockage et l'écran.
> L'**ACP** montre qu'un seul axe résume plus de la moitié de l'information : c'est **la puissance et le prix**. À droite, les PC gamers puissants ; à gauche, les PC simples et moins chers.

## Diapo 7 — La réponse · *Oussama*

> Voici notre réponse : **elle dépend du budget**.
> - Moins de 8 000 dirhams : le meilleur choix est un **PC professionnel d'occasion**, comme le ThinkPad T580.
> - Entre 8 000 et 15 000 : un **PC gamer neuf d'entrée de gamme**, comme le Lenovo LOQ ou le Legion.
> - Au-delà de 18 000 : chaque dirham rapporte beaucoup moins de performance.
>
> Pour les hypothèses : **H1 est fausse**, le Go de RAM coûte plus cher dans un laptop cher. **H2 et H3 sont confirmées.**

## Diapo 8 — L'application · *Oussama*

> Nous avons créé une application avec **Streamlit**. L'utilisateur choisit son budget et ses priorités.
> Par exemple, avec 10 000 dirhams, l'application recommande le ThinkPad d'occasion. Si on choisit « neuf seulement », elle recommande le Lenovo LOQ. Le classement change à chaque réglage.

*(Si possible, montrez l'application en direct : changez le budget, puis cochez « Neuf ».)*

## Diapo 9 — Bonus : Machine Learning · *Oussama*

> En bonus, nous avons entraîné un modèle qui devine si un laptop est une **bonne affaire**, sans voir son prix.
> Notre meilleur modèle obtient un score F1 de **0,81**, contre 0,35 pour un modèle qui répond au hasard.

## Diapo 10 — Conclusion · *Chaimae*

> Pour conclure : moins de 8 000 dirhams, choisissez un **PC pro d'occasion** ; entre 8 000 et 15 000, un **PC gamer neuf d'entrée de gamme** ; au-delà, payez seulement si vous avez un besoin précis.
> Notre travail a des limites : un seul site, une seule date, et le poids ou l'autonomie ne sont presque jamais publiés.
> **Merci pour votre attention. Nous sommes prêtes et prêts à répondre à vos questions.**

---

## Réponses courtes aux questions probables

**Pourquoi Ultrapc et pas Jumia ?**
> Jumia mélange beaucoup d'accessoires et de vendeurs différents. Electroplanet interdit la pagination dans son robots.txt. Ultrapc a des fiches techniques claires et autorise les pages produits.

**Pourquoi le kNN et pas la médiane ?**
> La médiane crée un pic artificiel. Le kNN garde la forme des données, car il s'appuie sur des laptops qui se ressemblent.

**Pourquoi garder les valeurs extrêmes ?**
> Ce ne sont pas des erreurs : ce sont de vrais laptops très chers ou très simples. Les supprimer cacherait des cas importants pour l'acheteur.

**Pourquoi le F1 macro ?**
> Avec le F1 classique, un modèle qui dit toujours « bonne affaire » aurait un bon score par hasard. Le F1 macro évite ce piège.

**Que feriez-vous pour améliorer le projet ?**
> Ajouter d'autres sites marocains, et utiliser de vrais tests de performance des processeurs pour un score plus précis.

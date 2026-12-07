# Bien-être numérique : ce que les données ne disent pas

Projet de Business Intelligence sous Tableau, ECAM-EPMI (cycle ingénieur, Convergence Énergie & Data).

Quatre tableaux de bord sur le lien entre usage du numérique, sommeil, stress et santé mentale, à partir d'une enquête de 10 000 répondants. En auditant les données en Python, j'ai découvert que **le jeu de données est synthétique** : chaque variable est tirée au hasard, indépendamment des autres. Aucune des conclusions du projet d'origine ne tient. Ce dépôt documente cet audit.

**[Voir les tableaux de bord corrigés en ligne sur Tableau Public](https://public.tableau.com/views/Bien-etre-numerique-audit/Bien-trenumriqueetquilibredevie)**

![Les 36 corrélations entre variables, toutes proches de zéro](figures/correlations.png)

## En bref

| | |
|---|---|
| Données | « Mental Health vs Technology Usage » (jeu publié en ligne) : 10 000 répondants, 14 colonnes |
| Outils | Tableau, Python (pandas, SciPy, matplotlib), Jupyter |
| Livrables | [Tableaux de bord en ligne](https://public.tableau.com/views/Bien-etre-numerique-audit/Bien-trenumriqueetquilibredevie), [notebook d'audit](notebooks/audit.ipynb), classeur Tableau corrigé, [présentation (PDF)](presentation/presentation.pdf) |

## Trois signes que les données sont fabriquées

1. **Des distributions plates.** L'âge, le sommeil, le temps d'écran, le jeu vidéo suivent tous une loi uniforme : autant de répondants dorment 4 h que 9 h.
2. **Des catégories parfaitement égales.** Un tiers de stress faible, moyen, élevé ; un quart par niveau de santé mentale ; un tiers d'hommes, de femmes et « autre ». Aucune valeur manquante.
3. **Aucun lien entre variables.** Les 36 corrélations sont comprises entre -0,03 et +0,03. Sur 36 tests, 2 dépassent le seuil de hasard, exactement ce qu'on attend par chance.

![Distributions des variables numériques](figures/distributions.png)

## Les conclusions d'origine, vérifiées

| Affirmation du projet | Mesuré | p-valeur | Verdict |
|---|---|---|---|
| Plus d'écran, plus de stress | corrélation -0,016 | 0,11 | non confirmée |
| Dormir plus de 7 h améliore la santé mentale | 2,50 contre 2,51 sur 4 | 0,48 | non confirmée |
| Le soutien psychologique réduit le stress | 2,01 avec contre 1,99 sans | 0,22 | non confirmée |
| Stress plus élevé chez les 36-45 ans | de 1,97 à 2,02 selon l'âge | 0,14 | non confirmée |
| Les 18-25 et 46-55 ans plus exposés aux écrans | de 7,8 à 8,1 h selon l'âge | 0,19 | non confirmée |
| Plus de jeu vidéo, moins de sommeil | corrélation +0,010 | 0,30 | non confirmée |

![Stress moyen selon le temps d'écran, avec marge d'erreur](figures/stress_ecran.png)

Les écarts visibles dans les tableaux de bord (stress de 1,97 à 2,02 selon l'âge) venaient de la lecture des décimales, sans marge d'erreur.

## Un score de bien-être circulaire

Le « score global de bien-être » du projet était calculé comme `0,4 × santé mentale + 0,3 × (3 - stress) + 0,3 × sommeil`. Le sommeil étant dans la formule, le score monte forcément avec le sommeil (corrélation de 0,63), alors que le vrai lien entre sommeil et santé mentale est nul (-0,009). L'échelle annoncée « sur 5 » allait en réalité de 1,6 à 4,9.

## Ce que j'en retiens

1. Regarder les distributions avant les moyennes.
2. Tester une différence avant de la commenter : 0,05 point sur une échelle de 1 à 3 ne veut rien dire sans marge d'erreur.
3. Ne jamais mettre dans un indicateur la variable dont on veut mesurer l'effet.
4. Vérifier la source : une vraie enquête nomme son organisme, son échantillonnage et ses questions.

## Les tableaux de bord : défauts de construction corrigés

En plus du problème de fond, les tableaux de bord avaient leurs propres défauts. Le classeur corrigé ([`tableau/bien_etre_numerique.twbx`](tableau/bien_etre_numerique.twbx)) les reprend un par un, par programme ([`src/corriger_tableau.py`](src/corriger_tableau.py)) :

| Défaut | Correction |
|---|---|
| « Corrélations » tracées sur 5 moyennes (une par tranche d'âge) | Un point par répondant |
| Carte de chaleur illisible (classes de 0,17 h de sommeil) | Classes de 1 h de sommeil et 2 h d'écran |
| Indice d'équilibre = moyenne des ratios sommeil / écran, affiché en % | Ratio des totaux, affiché en nombre |
| « Santé mentale moyenne 2,5 / 4 » : moyenne de catégories | Part des répondants en bonne ou excellente santé mentale |
| Scores composites annoncés « sur 5 » | Renommés avec leur vraie échelle, le sommeil signalé dans l'indice de bien-être |
| Valeurs à 5 ou 6 décimales (stress 1,997015) | Une décimale pour les heures, deux pour le stress |
| Tranches d'âge triées par valeur, niveaux de santé mentale par ordre alphabétique | Ordre des âges ; de « Mauvaise » à « Excellente », couleurs en dégradé |
| Libellés en anglais, fautes (« Répartitons », « soutient », « santé mental »), emojis | Titres réécrits, champs et valeurs en français |
| Source présentée comme une enquête | Mention « jeu de données synthétique » dans chaque pied de page |

La version rendue en cours reste disponible dans [`tableau/bien_etre_numerique_origine.twbx`](tableau/bien_etre_numerique_origine.twbx).

## Organisation

```
donnees/bien_etre_numerique.csv     extrait du classeur Tableau (10 000 lignes)
notebooks/audit.ipynb               audit complet, tests et graphiques
tableau/                            classeurs Tableau corrigé et d'origine
src/corriger_tableau.py             corrections du classeur
figures/                            graphiques de l'audit et captures d'origine
presentation/                       support de présentation (PDF)
```

Le même tableau de bord avant et après correction :

| Avant | Après |
|---|---|
| ![Avant](figures/origine/dashboard2.png) | ![Après](figures/tableau/dashboard2.png) |

Tableau de bord de synthèse corrigé : les nuages de points montrent maintenant les 10 000 répondants, sans aucune tendance.

![Tableau de bord de synthèse corrigé](figures/tableau/dashboard4.png)

Les deux autres tableaux de bord corrigés :

![Profil des répondants](figures/tableau/dashboard1.png)

![Habitudes quotidiennes](figures/tableau/dashboard3.png)

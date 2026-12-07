# Permis de construire de San Francisco : analyse SQL et tableau de bord

Projet Data & Business Intelligence, ECAM-EPMI (cycle ingénieur, Convergence Énergie & Data).

À partir des permis de construire publiés par la ville de San Francisco, l'objectif est de comprendre l'activité du BTP local : quels travaux, combien ils coûtent, combien de temps l'administration met à les autoriser, et qui les réalise. Le sujet rejoint mon alternance dans les travaux spéciaux, où le suivi des chantiers et la qualité des données sont des sujets quotidiens.

![Aperçu du tableau de bord](images/apercu-volume.png)

## En bref

| | |
|---|---|
| Données | 1 128 405 lignes de permis et 682 132 contacts (DataSF), 2013-2019 |
| Outils | PostgreSQL, pgAdmin, SQL (CTE, fonctions de fenêtrage, percentiles, jointures), HTML/JavaScript pour le tableau de bord |
| Livrables | 20 indicateurs en SQL, tableau de bord interactif, [présentation (PDF)](presentation/presentation.pdf) |

## Ce que montrent les données

- **Le neuf est rare et lent.** Les constructions neuves font 1,3 % des permis, mais attendent en moyenne 470 jours entre le dépôt et la délivrance (médiane 272 jours). Une petite modification au guichet est délivrée en 5 jours.
- **Les budgets dérivent sur les gros projets.** Parmi les permis neufs dont le coût a été révisé, 67 % sont revus à la hausse, avec un écart moyen de 7,9 millions de dollars.
- **Un permis sur cinq n'aboutit pas.** 20 % des permis ont expiré et 2,3 % ont été annulés ; seuls 54,5 % sont achevés.
- **L'argent est très concentré.** Le Financial District / South Beach cumule 25 milliards de dollars de travaux estimés, plus du double du quartier suivant.
- **Les délais varient selon le district.** Le district 10 attend en moyenne 61 jours, deux fois plus que le district 3 (31 jours).
- **La ville se densifie par petites touches.** Le changement d'usage le plus fréquent est la maison individuelle transformée en deux logements (4 052 permis).
- **La donnée sur les acteurs est lacunaire.** 51,7 % des permis n'ont aucun contact renseigné, ce qui limite l'analyse des entreprises.

## Tableau de bord

Le fichier [`tableau-de-bord/index.html`](tableau-de-bord/index.html) s'ouvre directement dans un navigateur, sans serveur ni dépendance. Il comprend cinq onglets (volume, coûts, délais et statuts, usages, acteurs), une infobulle sur chaque barre, un bouton « Tableau » sur chaque graphique et un thème clair et sombre.

![Onglet délais et statuts, thème sombre](images/apercu-delais.png)

Pour le régénérer après une modification des données :

```bash
python3 tableau-de-bord/construire.py
```

## Les 20 indicateurs

| Partie | Indicateurs |
|---|---|
| 1. Volume | répartition par type, évolution annuelle avec `LAG`, quartiers les plus actifs, saisonnalité |
| 2. Coûts | moyenne, médiane et extrêmes par type ; respect des estimations ; permis les plus chers ; montant par quartier |
| 3. Délais et statuts | délai de délivrance par type et par district, statuts, projets abandonnés |
| 4. Usages | changements d'usage, ajout d'étages, type de construction, logements gagnés |
| 5. Acteurs | rôles, entreprises les plus présentes, contacts par permis, permis sans contact |

## Organisation

```
sql/
  01_vue_permis.sql     conversion des dates une seule fois, dans une vue
  02_kpi.sql            les 20 indicateurs, commentés
tests/
  jeu_test.sql          petit jeu de données synthétique
  verifications.sql     contrôles sur les cas limites
  lancer.sh             exécute le tout sur une base PostgreSQL
donnees/
  kpi.json              résultats des requêtes sur le jeu complet
tableau-de-bord/
  modele.html           page du tableau de bord
  construire.py         insère les résultats dans la page
  index.html            page finale, autonome
presentation/
  presentation.pdf      support de soutenance, 17 diapositives
```

## Choix techniques

- **Une vue pour les dates.** Les dates ont été importées en texte. Au lieu de répéter `TO_TIMESTAMP(...)` dans chaque requête, la vue `permis` les convertit une fois et calcule le délai en jours par simple soustraction de dates.
- **Des médianes à côté des moyennes.** Les coûts déclarés comptent beaucoup de valeurs à 0 ou 1 $ et quelques montants extrêmes. La médiane donne le coût typique ; les estimations de moins de 1 000 $ sont écartées du calcul des dépassements.
- **Des jointures qui ne dupliquent pas.** Un permis peut avoir plusieurs contacts. Le taux de permis sans contact est calculé avec `NOT EXISTS` : la première version, en `LEFT JOIN` puis `COUNT(*)`, comptait un permis autant de fois qu'il avait de contacts et annonçait 60 % au lieu de 72 % pour les rénovations.
- **Des requêtes testées.** `tests/lancer.sh` exécute la vue et les 20 requêtes sur un jeu synthétique, puis vérifie les cas limites : date vide, délivrance antérieure au dépôt, estimation à 1 $, permis à plusieurs adresses.

```bash
PGHOST=localhost PGUSER=postgres PGDATABASE=permis ./tests/lancer.sh
```

## Limites

- `permit_number` n'est pas unique : un permis qui couvre plusieurs adresses compte plusieurs lignes.
- Les coûts sont déclaratifs et non vérifiés. Le permis le plus cher (921 millions de dollars pour une modification au guichet, expirée) ressemble à une erreur de saisie.
- Les champs étages et logements sont peu remplis : les indicateurs 14 et 16 sont indicatifs.
- Le tableau de bord reprend les premières lignes de chaque résultat ; les requêtes donnent le détail complet.

## Recommandations issues de l'analyse

1. Rendre les contacts obligatoires au dépôt : sans eux, impossible de suivre les entreprises.
2. Contrôler les coûts déclarés à la saisie (minimum plausible selon le type de travaux).
3. Suivre les délais par district pour comprendre l'écart du district 10.
4. Relancer les titulaires avant expiration : un permis sur cinq expire sans être réalisé.

## Données

Ville de San Francisco, DataSF : *Building Permits* et *Building Permits Contacts* (données ouvertes). Les fichiers bruts ne sont pas inclus dans ce dépôt en raison de leur taille.

# Dynamique démographique mondiale 2025

Projet de Business Intelligence sous Tableau, ECAM-EPMI (cycle ingénieur, Convergence Énergie & Data).

Quatre tableaux de bord interactifs sur la population de 233 pays et territoires en 2025 : répartition, croissance, structure par âge et urbanisation, et les liens entre ces indicateurs. Le projet a ensuite été audité en Python, ce qui a mis au jour plusieurs erreurs de calcul, corrigées dans le classeur.

**[Voir les tableaux de bord en ligne sur Tableau Public](https://public.tableau.com/views/population_mondiale_2025-2/Tableaudebord4)**

![Indicateurs par continent](figures/continents.png)

## En bref

| | |
|---|---|
| Données | Worldometer 2025, d'après les projections des Nations unies : 233 pays, 11 indicateurs |
| Outils | Tableau, Python (pandas, matplotlib), Jupyter |
| Livrables | [Tableaux de bord en ligne](https://public.tableau.com/views/population_mondiale_2025-2/Tableaudebord4), classeur Tableau corrigé, notebook d'audit, [présentation (PDF)](presentation/presentation.pdf) |

## Ce que montrent les données

- **8,23 milliards d'habitants**, dont 35 % en Inde et en Chine.
- **L'Afrique fait près de la moitié de la croissance mondiale** : 19 % de la population, mais 47 % des habitants gagnés en 2025 (+2,3 % par an, âge médian de 20 ans).
- **L'Europe est le seul continent qui recule** (-0,1 % par an, âge médian de 43 ans). Parmi les pays de plus d'un million d'habitants, 9 des 10 plus fortes baisses sont européennes.
- **Un pays sur quatre perd déjà des habitants.**
- **C'est l'âge de la population qui prédit la croissance**, bien plus que l'urbanisation : corrélation de rang de -0,86 entre âge médian et croissance, contre -0,41 pour l'urbanisation.

![Âge médian et croissance par pays](figures/age_croissance.png)

![Plus fortes hausses et baisses](figures/top_croissance.png)

## L'audit : ce que j'ai corrigé dans la version de cours

| Problème | Effet dans les tableaux de bord | Correction |
|---|---|---|
| Le champ `Continent` listait 62 pays à la main | 172 pays (17 % de la population) classés « Other », graphiques par continent faussés | Formule couvrant les 233 pays |
| Moyennes simples des pays | Tuvalu pesait autant que l'Inde : urbanisation mondiale de 60,8 % au lieu de **57,7 %** | Moyennes pondérées par la population |
| Classements sur tous les territoires | Tokelau (2 608 habitants) premier en croissance, îles Cook dernières | Pays de plus d'un million d'habitants seulement |
| Solde migratoire mal importé | Inde à -495,753 au lieu de -495 753 (séparateur de milliers lu comme une virgule) | Réparé dans `src/preparer.py` |
| Libellés en anglais, emojis, pied de page identique sur les 4 tableaux | Lecture plus difficile | Libellés en français, titres sobres |

Le détail et les chiffres avant / après sont dans le [notebook d'audit](notebooks/analyse.ipynb).

Le même tableau de bord avant et après correction :

| Avant | Après |
|---|---|
| ![Avant](figures/origine/dashboard3.png) | ![Après](figures/tableau/dashboard3.png) |

## Le classeur Tableau

![Tableau de bord 4 corrigé](figures/tableau/dashboard4.png)


- [`tableau/population_mondiale_2025.twbx`](tableau/population_mondiale_2025.twbx) : version corrigée, à ouvrir avec Tableau Public ou Tableau Desktop.
- [`tableau/population_mondiale_2025_origine.twbx`](tableau/population_mondiale_2025_origine.twbx) : version rendue en cours.

Les corrections ont été appliquées par programme (`src/corriger_tableau.py`) : le fichier `.twb` est du XML, que le script modifie directement.

## Organisation

```
donnees/
  population_2025_brut.csv     extrait du classeur Tableau
  population_2025_propre.csv   continent, solde migratoire réparé, indicateur > 1 M hab.
src/
  preparer.py                  nettoyage des données
  corriger_tableau.py          corrections du classeur Tableau
notebooks/
  analyse.ipynb                audit, indicateurs corrigés, graphiques
tableau/                       classeurs corrigé et d'origine
figures/
presentation/
```

## Limites

- Ce sont des **projections pour 2025**, pas des recensements. L'Ukraine y apparaît en forte croissance (+3 %), à cause de l'hypothèse de retour des réfugiés.
- L'âge médian mondial est approché par la moyenne des âges médians pondérée par la population.
- Données d'une seule année : les tendances se lisent dans les taux de croissance, pas dans une série temporelle.

## Source

Worldometer, *Population by Country 2025*, à partir des *World Population Prospects* des Nations unies.

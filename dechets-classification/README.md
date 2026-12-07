# Classification des déchets par deep learning

Projet de vision par ordinateur, ECAM-EPMI (cycle ingénieur, Convergence Énergie & Data).

Un modèle reconnaît, à partir d'une photo, la matière d'un déchet parmi six classes : carton, verre, métal, papier, plastique ou non recyclable. L'objectif est d'automatiser une partie du tri, aujourd'hui lent et coûteux quand il est fait à la main.

![Une image par classe](figures/exemples.png)

## En bref

| | |
|---|---|
| Données | TrashNet (Stanford) : 2 527 photos, 6 classes |
| Outils | Python, TensorFlow / Keras, scikit-learn, Jupyter |
| Résultat | **85 % d'accuracy sur un jeu de test jamais vu**, contre 66 % pour le premier modèle |
| Livrables | 2 notebooks, code d'entraînement, [présentation (PDF)](presentation/presentation.pdf) |

## Démarche

1. **Exploration** ([notebook 01](notebooks/01_exploration.ipynb)) : 6 classes déséquilibrées (594 images de papier, seulement 137 de non recyclable), toutes en 512 × 384 sur fond uni.
2. **Premier modèle : un CNN entraîné de zéro.** Trois blocs convolution + max pooling, dropout, augmentation de données (miroir, rotation, zoom). Il plafonne à **66 %**.
3. **Deuxième modèle : le transfert learning.** On part de MobileNet, déjà entraîné sur 1,2 million d'images ImageNet. On entraîne d'abord une petite tête de classification, base gelée, puis on ajuste les trois derniers blocs avec un pas d'apprentissage 100 fois plus petit. Résultat : **85 %**.
4. **Évaluation** ([notebook 02](notebooks/02_modeles.ipynb)) : score par classe, matrices de confusion, analyse des erreurs.

## Résultats

| Modèle | Accuracy (test) | F1 moyen | Paramètres entraînés | Entraînement |
|---|---|---|---|---|
| CNN d'origine | 66 % | 0,64 | 6,5 M | 4 min |
| MobileNet, transfert + fine-tuning | **85 %** | **0,84** | 1,9 M | 12 min |

*Mesures sur 379 images de test, processeur à 2 cœurs, sans GPU.*

![Score F1 par classe](figures/f1_par_classe.png)

Toutes les classes progressent, le verre et le métal le plus. L'erreur principale restante : 13 verres sur 75 pris pour du métal (reflets, formes cylindriques).

![Matrices de confusion](figures/matrices_confusion.png)

## Ce que j'ai corrigé par rapport à la version de cours

- **Un vrai jeu de test.** La première version découpait les données en 80/20 : le même jeu servait à arrêter l'entraînement et à donner le score final, ce qui le rend optimiste. Le découpage est maintenant 70 / 15 / 15, stratifié par classe et enregistré dans [`resultats/decoupage.csv`](resultats/decoupage.csv).
- **Les bonnes métriques au bon endroit.** Le « 27 % de précision » annoncé pour la classe non recyclable était en fait un score F1 (la précision était de 41 %).
- **Un code réutilisable.** Les deux modèles et le découpage sont dans `src/`. Une seule commande réentraîne et réévalue, avec une graine fixe.

## Limites

- **Conditions idéales.** Un seul objet par photo, sur fond uni, bien éclairé. En centre de tri (objets mélangés, sales, sur un tapis roulant), le score serait plus bas.
- **Classe non recyclable sous-représentée.** Avec 20 images de test, son score varie de 5 points à chaque image bien ou mal classée.
- **Petit jeu de données.** 2 527 images au total. Le transfert learning compense en partie, mais plus d'images resteraient le meilleur levier.

## Reproduire

```bash
pip install -r requirements.txt

# Données : TrashNet, archive dataset-resized.zip (github.com/garythung/trashnet)
unzip dataset-resized.zip -d data/

# Poids ImageNet de MobileNet (Keras)
curl -L -o data/mobilenet_1_0_224_tf_no_top.h5 \
  https://github.com/fchollet/deep-learning-models/releases/download/v0.6/mobilenet_1_0_224_tf_no_top.h5

cd src
python entrainer.py --modele cnn       --images ../data/dataset-resized
python entrainer.py --modele mobilenet --images ../data/dataset-resized --poids ../data/mobilenet_1_0_224_tf_no_top.h5
python figures.py
```

## Organisation

```
src/
  donnees.py         découpage stratifié et chargement des images (tf.data)
  modeles.py         CNN d'origine et MobileNet en transfert
  entrainer.py       entraînement, évaluation sur le test, export JSON
  figures.py         graphiques du README et de la présentation
notebooks/
  01_exploration.ipynb
  02_modeles.ipynb
resultats/           découpage, scores, historiques, matrices de confusion
figures/
presentation/        support de soutenance (PDF)
```

## Données

TrashNet, Gary Thung et Mindy Yang, Stanford CS 229 (2016) : [github.com/garythung/trashnet](https://github.com/garythung/trashnet). Les images ne sont pas incluses dans ce dépôt.

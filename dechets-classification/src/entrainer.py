"""Entraîne un modèle puis l'évalue sur le jeu de test.

Usage :
    python src/entrainer.py --modele cnn       --images data/dataset-resized
    python src/entrainer.py --modele mobilenet --images data/dataset-resized --poids mobilenet_1_0_224_tf_no_top.h5

Écrit resultats/<modele>.json : historique d'entraînement, score sur le test,
rapport par classe et matrice de confusion.
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np
from tensorflow import keras
from sklearn.metrics import classification_report, confusion_matrix

from donnees import CLASSES, decouper, jeu_tf, lire_decoupage
import modeles

RACINE = Path(__file__).resolve().parent.parent


def arret_precoce():
    # Comme dans le projet d'origine : on surveille la perte de validation
    # et on garde les poids de la meilleure époque.
    return keras.callbacks.EarlyStopping(monitor="val_loss", patience=3, restore_best_weights=True)


def fusionner(*historiques):
    total = {}
    for h in historiques:
        for cle, valeurs in h.history.items():
            total.setdefault(cle, []).extend(float(v) for v in valeurs)
    return total


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--modele", choices=["cnn", "mobilenet"], required=True)
    p.add_argument("--images", type=Path, required=True)
    p.add_argument("--poids", help="poids ImageNet de MobileNet (fichier .h5)")
    a = p.parse_args()

    keras.utils.set_random_seed(42)
    fichier_decoupage = RACINE / "resultats" / "decoupage.csv"
    if not fichier_decoupage.exists():
        decouper(a.images, fichier_decoupage)
    lignes = lire_decoupage(fichier_decoupage)

    taille = 128 if a.modele == "cnn" else 224
    train = jeu_tf(a.images, lignes, "train", taille, melanger=True)
    val = jeu_tf(a.images, lignes, "val", taille)
    test = jeu_tf(a.images, lignes, "test", taille)

    debut = time.time()
    phases = []
    if a.modele == "cnn":
        modele = modeles.cnn_origine(len(CLASSES), taille)
        modele.compile(optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"])
        h = modele.fit(train, validation_data=val, epochs=20, callbacks=[arret_precoce()], verbose=2)
        historique = fusionner(h)
        phases.append({"nom": "Entraînement complet", "epoques": len(h.history["loss"])})
    else:
        modele, base = modeles.mobilenet_transfert(len(CLASSES), a.poids, taille)

        # Phase 1 : base gelée, seule la tête de classification apprend
        modele.compile(optimizer=keras.optimizers.Adam(1e-3),
                       loss="sparse_categorical_crossentropy", metrics=["accuracy"])
        h1 = modele.fit(train, validation_data=val, epochs=12, callbacks=[arret_precoce()], verbose=2)

        # Phase 2 : on dégèle les derniers blocs avec un pas d'apprentissage 100 fois plus petit
        base.trainable = True
        debut_degel = [l.name for l in base.layers].index("conv_dw_11")
        for couche in base.layers[:debut_degel]:
            couche.trainable = False
        modele.compile(optimizer=keras.optimizers.Adam(1e-5),
                       loss="sparse_categorical_crossentropy", metrics=["accuracy"])
        h2 = modele.fit(train, validation_data=val, epochs=10, callbacks=[arret_precoce()], verbose=2)
        historique = fusionner(h1, h2)
        phases.append({"nom": "Base gelée", "epoques": len(h1.history["loss"])})
        phases.append({"nom": "Fine-tuning des 3 derniers blocs", "epoques": len(h2.history["loss"])})

    duree = time.time() - debut
    perte_test, precision_test = modele.evaluate(test, verbose=0)
    y_vrai = np.concatenate([y.numpy() for _, y in test])
    y_pred = modele.predict(test, verbose=0).argmax(axis=1)

    resultat = {
        "modele": a.modele,
        "parametres": int(modele.count_params()),
        "parametres_entraines": int(sum(np.prod(w.shape) for w in modele.trainable_weights)),
        "taille_image": taille,
        "duree_entrainement_s": round(duree),
        "phases": phases,
        "historique": historique,
        "test": {"accuracy": float(precision_test), "loss": float(perte_test), "n": int(len(y_vrai))},
        "rapport": classification_report(y_vrai, y_pred, target_names=CLASSES, output_dict=True),
        "matrice_confusion": confusion_matrix(y_vrai, y_pred).tolist(),
        "classes": CLASSES,
    }
    sortie = RACINE / "resultats" / f"{a.modele}.json"
    sortie.write_text(json.dumps(resultat, indent=2, ensure_ascii=False))
    print(f"{a.modele} : accuracy test {precision_test:.3f} en {duree / 60:.1f} min -> {sortie}")


if __name__ == "__main__":
    main()

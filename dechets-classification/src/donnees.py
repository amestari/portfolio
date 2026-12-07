"""Découpage du jeu d'images et création des pipelines tf.data.

Le notebook d'origine utilisait un seul découpage 80/20 : le jeu de validation
servait à la fois à arrêter l'entraînement (early stopping) et à mesurer le score
final, ce qui rend ce score optimiste. Ici on fixe un découpage en trois parts,
stratifié par classe et enregistré dans un CSV pour être reproductible :
70 % entraînement, 15 % validation, 15 % test (jamais vu pendant l'entraînement).
"""
from pathlib import Path
import csv
import random

CLASSES = ["cardboard", "glass", "metal", "paper", "plastic", "trash"]
NOMS_FR = {
    "cardboard": "Carton", "glass": "Verre", "metal": "Métal",
    "paper": "Papier", "plastic": "Plastique", "trash": "Non recyclable",
}
GRAINE = 42


def decouper(dossier_images: Path, fichier_csv: Path, parts=(0.70, 0.15, 0.15)):
    """Écrit fichier_csv (chemin, classe, partie) avec un découpage stratifié."""
    rng = random.Random(GRAINE)
    lignes = []
    for classe in CLASSES:
        fichiers = sorted(p.name for p in (dossier_images / classe).glob("*.jpg"))
        rng.shuffle(fichiers)
        n = len(fichiers)
        n_train = round(n * parts[0])
        n_val = round(n * parts[1])
        for i, nom in enumerate(fichiers):
            partie = "train" if i < n_train else "val" if i < n_train + n_val else "test"
            lignes.append((f"{classe}/{nom}", classe, partie))
    fichier_csv.parent.mkdir(parents=True, exist_ok=True)
    with open(fichier_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["fichier", "classe", "partie"])
        w.writerows(lignes)
    return lignes


def lire_decoupage(fichier_csv: Path):
    with open(fichier_csv) as f:
        return list(csv.DictReader(f))


def jeu_tf(dossier_images: Path, lignes, partie: str, taille: int, lot: int = 32, melanger: bool = False):
    """Renvoie un tf.data.Dataset (image uint8 redimensionnée, indice de classe)."""
    import tensorflow as tf

    choisies = [l for l in lignes if l["partie"] == partie]
    chemins = [str(dossier_images / l["fichier"]) for l in choisies]
    etiquettes = [CLASSES.index(l["classe"]) for l in choisies]

    def charger(chemin, etiquette):
        image = tf.io.decode_jpeg(tf.io.read_file(chemin), channels=3)
        image = tf.image.resize(image, (taille, taille))
        return image, etiquette

    ds = tf.data.Dataset.from_tensor_slices((chemins, etiquettes))
    ds = ds.map(charger, num_parallel_calls=tf.data.AUTOTUNE).cache()
    if melanger:
        ds = ds.shuffle(len(chemins), seed=GRAINE, reshuffle_each_iteration=True)
    return ds.batch(lot).prefetch(tf.data.AUTOTUNE)

"""Les deux modèles comparés."""
from tensorflow import keras
from tensorflow.keras import layers


def augmentation():
    # Mêmes transformations que le projet d'origine
    return keras.Sequential([
        layers.RandomFlip("horizontal"),
        layers.RandomRotation(0.1),
        layers.RandomZoom(0.1),
    ], name="augmentation")


def cnn_origine(nb_classes: int, taille: int = 128):
    """CNN « optimisé » du projet d'origine, à l'identique : 3 blocs Conv/MaxPool,
    Dropout 0,5, Dense 256. Environ 6,5 millions de paramètres."""
    return keras.Sequential([
        layers.Input(shape=(taille, taille, 3)),
        augmentation(),
        layers.Rescaling(1.0 / 255),
        layers.Conv2D(32, 3, activation="relu"),
        layers.MaxPooling2D(),
        layers.Conv2D(64, 3, activation="relu"),
        layers.MaxPooling2D(),
        layers.Conv2D(128, 3, activation="relu"),
        layers.MaxPooling2D(),
        layers.Dropout(0.5),
        layers.Flatten(),
        layers.Dense(256, activation="relu"),
        layers.Dense(nb_classes, activation="softmax"),
    ], name="cnn_origine")


def mobilenet_transfert(nb_classes: int, poids: str, taille: int = 224):
    """MobileNet pré-entraîné sur ImageNet (1,2 million d'images) : on réutilise
    ses filtres déjà appris et on n'entraîne qu'une petite tête de classification.
    Renvoie (modèle complet, base convolutive) pour pouvoir dégeler la base ensuite."""
    base = keras.applications.MobileNet(
        input_shape=(taille, taille, 3), include_top=False, weights=poids
    )
    base.trainable = False
    entree = layers.Input(shape=(taille, taille, 3))
    x = augmentation()(entree)
    x = keras.applications.mobilenet.preprocess_input(x)  # pixels ramenés dans [-1, 1]
    x = base(x, training=False)  # BatchNorm figée, même pendant le fine-tuning
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(0.3)(x)
    sortie = layers.Dense(nb_classes, activation="softmax")(x)
    return keras.Model(entree, sortie, name="mobilenet_transfert"), base

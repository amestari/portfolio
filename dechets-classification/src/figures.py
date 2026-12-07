"""Génère les figures du README et de la présentation à partir de resultats/*.json."""
import json
import random
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np
from PIL import Image

from donnees import CLASSES, NOMS_FR

RACINE = Path(__file__).resolve().parent.parent
FIG = RACINE / "figures"
BLEU, ORANGE, GRIS, ENCRE, TEXTE = "#2370CD", "#E0611F", "#B9BEC6", "#14213D", "#4A5568"
NOMS_MODELES = {"cnn": "CNN d'origine", "mobilenet": "MobileNet (transfert)"}

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": "#C2C2C2",
    "axes.labelcolor": TEXTE, "xtick.color": TEXTE, "ytick.color": TEXTE,
    "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 150,
})


VIRGULE = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))


def fr(v):
    return f"{v:.2f}".replace(".", ",")


def charger(nom):
    return json.loads((RACINE / "resultats" / f"{nom}.json").read_text())


def f1_par_classe(r):
    return [r["rapport"][c]["f1-score"] for c in CLASSES]


def comparaison(cnn, mob):
    ordre = sorted(range(len(CLASSES)), key=lambda i: -f1_par_classe(mob)[i])
    noms = [NOMS_FR[CLASSES[i]] for i in ordre]
    a, b = np.array(f1_par_classe(cnn))[ordre], np.array(f1_par_classe(mob))[ordre]
    y = np.arange(len(noms))
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.barh(y - 0.19, a, height=0.34, color=GRIS, label=NOMS_MODELES["cnn"])
    ax.barh(y + 0.19, b, height=0.34, color=BLEU, label=NOMS_MODELES["mobilenet"])
    for i in range(len(noms)):
        ax.text(a[i] + 0.01, y[i] - 0.19, fr(a[i]), va="center", fontsize=9, color=TEXTE)
        ax.text(b[i] + 0.01, y[i] + 0.19, fr(b[i]), va="center", fontsize=9, color=ENCRE, weight="bold")
    ax.set_yticks(y, noms)
    ax.invert_yaxis()
    ax.set_xlim(0, 1.08)
    ax.set_xlabel("Score F1 sur le jeu de test (1 = parfait)")
    ax.grid(axis="x", color="#E7E7E7")
    ax.set_axisbelow(True)
    ax.xaxis.set_major_formatter(VIRGULE)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False)
    fig.tight_layout()
    fig.savefig(FIG / "f1_par_classe.png")
    plt.close(fig)


def courbes(cnn, mob):
    fig, ax = plt.subplots(figsize=(8, 4))
    for r, couleur in ((cnn, GRIS), (mob, BLEU)):
        h = r["historique"]["val_accuracy"]
        ax.plot(range(1, len(h) + 1), h, color=couleur, lw=2.2, label=NOMS_MODELES[r["modele"]])
    fin_gel = mob["phases"][0]["epoques"]
    ax.axvline(fin_gel + 0.5, color="#C2C2C2", lw=1)
    ax.text(fin_gel + 0.8, 0.42, "MobileNet :\ndébut du\nfine-tuning", fontsize=9, color=TEXTE)
    ax.set_xlabel("Époque")
    ax.set_ylabel("Accuracy de validation")
    ax.set_ylim(0.3, 1)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0%}".replace("%", " %")))
    ax.grid(axis="y", color="#E7E7E7")
    ax.legend(frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(FIG / "courbes_validation.png")
    plt.close(fig)


def matrices(cnn, mob):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    noms = [NOMS_FR[c] for c in CLASSES]
    for ax, r in zip(axes, (cnn, mob)):
        m = np.array(r["matrice_confusion"], dtype=float)
        part = m / m.sum(axis=1, keepdims=True)
        ax.imshow(part, cmap="Blues", vmin=0, vmax=1)
        for i in range(len(noms)):
            for j in range(len(noms)):
                if m[i, j]:
                    ax.text(j, i, int(m[i, j]), ha="center", va="center", fontsize=9,
                            color="white" if part[i, j] > 0.55 else ENCRE)
        ax.set_xticks(range(len(noms)), noms, rotation=40, ha="right")
        ax.set_yticks(range(len(noms)), noms)
        ax.set_title(f"{NOMS_MODELES[r['modele']]} : {r['test']['accuracy']:.0%}".replace("%", " %"), color=ENCRE, loc="left")
        ax.set_xlabel("Classe prédite")
        ax.spines[:].set_visible(False)
    axes[0].set_ylabel("Vraie classe")
    fig.tight_layout()
    fig.savefig(FIG / "matrices_confusion.png")
    plt.close(fig)


def exemples(dossier_images: Path):
    random.seed(3)
    fig, axes = plt.subplots(1, len(CLASSES), figsize=(12, 2.4))
    for ax, c in zip(axes, CLASSES):
        f = random.choice(sorted((dossier_images / c).glob("*.jpg")))
        ax.imshow(Image.open(f))
        ax.set_title(NOMS_FR[c], color=ENCRE)
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(FIG / "exemples.png")
    plt.close(fig)


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    cnn, mob = charger("cnn"), charger("mobilenet")
    comparaison(cnn, mob)
    courbes(cnn, mob)
    matrices(cnn, mob)
    exemples(RACINE / "data" / "dataset-resized")
    print("figures écrites dans", FIG)

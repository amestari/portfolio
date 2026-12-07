"""Insère donnees/kpi.json dans le modèle et écrit tableau-de-bord/index.html (page autonome)."""
import json
from pathlib import Path

ici = Path(__file__).resolve().parent
donnees = json.loads((ici.parent / "donnees" / "kpi.json").read_text(encoding="utf-8"))
modele = (ici / "modele.html").read_text(encoding="utf-8")
page = modele.replace("/*DONNEES*/null", json.dumps(donnees, ensure_ascii=False))
(ici / "index.html").write_text(page, encoding="utf-8")
print("index.html écrit")

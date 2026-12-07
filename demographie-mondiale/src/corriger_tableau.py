"""Corrige le classeur Tableau d'origine (.twb) sans passer par l'interface.

Usage : python src/corriger_tableau.py ORIGINE.twb SORTIE.twb

1. Continent : une formule CASE couvrant les 233 pays remplace la liste de 62 pays
   (les autres tombaient dans « Other »), dans toutes les copies du champ.
2. Indicateurs mondiaux et par continent : moyennes pondérées par la population
   au lieu de la moyenne simple des pays.
3. Classements et extrêmes : limités aux pays de plus d'un million d'habitants,
   en filtre de contexte pour qu'il s'applique avant le Top 10.
4. Libellés : noms de champs en français, titres sans emojis ni chevrons,
   pied de page propre à chaque tableau de bord.
"""
import re
import sys
from pathlib import Path

import pandas as pd
from lxml import etree

RACINE = Path(__file__).resolve().parent.parent
DS = "[federated.05kbwj30akzji11ausyyn1qlomr6]"

NOUVEAUX_CHAMPS = {
    "urb": ("[Calculation_900000000000000001]", "Urbanisation pondérée", "real", "measure", "quantitative",
            "SUM(IF NOT ISNULL([Urban Pop %]) THEN [Urban Pop %] * [Population 2025] END)\n"
            "/ SUM(IF NOT ISNULL([Urban Pop %]) THEN [Population 2025] END)"),
    "age": ("[Calculation_900000000000000002]", "Âge médian pondéré", "real", "measure", "quantitative",
            "SUM([Median Age] * [Population 2025]) / SUM([Population 2025])"),
    "cro": ("[Calculation_900000000000000003]", "Croissance pondérée", "real", "measure", "quantitative",
            "SUM([Yearly Change] * [Population 2025]) / SUM([Population 2025])"),
    "1m": ("[Calculation_900000000000000004]", "Plus d'1 million d'habitants", "boolean", "dimension", "nominal",
           "[Population 2025] >= 1000000"),
}
DENSITE_PONDEREE = "[Calculation_527554477516144646]"

LIBELLES = {
    "[Country (or dependency)]": "Pays", "[Population 2025]": "Population 2025",
    "[Yearly Change]": "Croissance annuelle", "[Median Age]": "Âge médian",
    "[Urban Pop %]": "Population urbaine", "[Density (P/Km²)]": "Densité (hab./km²)",
    "[Fert. Rate]": "Fécondité", "[Land Area (Km²)]": "Superficie (km²)",
    "[Net Change]": "Variation nette", "[World Share]": "Part mondiale",
    "[Migrants (net)]": "Solde migratoire",
}

# Remplacements de mesures, feuille par feuille
REMPLACEMENTS = {
    "KPI – Urbanisation mondiale moyenne": {"[avg:Urban Pop %:qk]": "urb"},
    "KPI-Urbanisation moyenne": {"[avg:Urban Pop %:qk]": "urb"},
    "Urbanisation moyenne par continent": {"[avg:Urban Pop %:qk]": "urb"},
    "KPI-Âge médian ": {"[avg:Median Age:qk]": "age"},
    "KPI-Âge médian mondial": {"[avg:Median Age:qk]": "age"},
    "Âge médian par continent": {"[avg:Median Age:qk]": "age"},
    "KPI-Croissance anuelle": {"[avg:Yearly Change:qk]": "cro"},
    "Densité moyenne par continent": {"[avg:Density (P/Km²):qk]": "dens"},
}
FILTRE_1M = [
    "Top 10 des pays en décroissance démographique (2025)",
    "Top 10 – Croissance démographique 2025",
    "Top 10 – Croissance démographique 2025 (2)",
    "🔼 Croissance démographique maximale",
    "🔽 Décroissance démographique maximale",
]
PIEDS = {
    "Dashboard 2 — Dynamiques démographiques": "Démographie mondiale 2025 – Croissance et décroissance",
    "Dashboard 3- Structure de la population mondiale": "Démographie mondiale 2025 – Structure de la population",
    "Tableau de bord 4": "Démographie mondiale 2025 – Dynamiques et corrélations",
}
# Titre de chaque feuille, réécrit en entier
TITRES = {
    "Carte - croissance démographique 2025": "Carte de la croissance démographique – 2025",
    "Carte-répartition mondiale de la population": "Répartition mondiale de la population en 2025",
    "Corrélation - croissance vs urbanisation": "Urbanisation et croissance démographique – 2025",
    "Corrélation - Âge médian vs Croissance": "Âge médian et croissance démographique – 2025",
    "Corrélation Urbanisation / Âge médian": "Urbanisation et âge médian (2025)",
    "Densité moyenne par continent": "Densité de population par continent (hab./km²)",
    "KPI – Urbanisation mondiale moyenne": "Population urbaine mondiale (2025)",
    "KPI-Croissance anuelle": "Croissance annuelle mondiale",
    "KPI-Densité moyenne mondiale (hab./km² – 2025)": "Densité mondiale (hab./km² – 2025)",
    "KPI-Population mondiale": "Population mondiale (2025)",
    "KPI-Urbanisation moyenne": "Population urbaine mondiale",
    "KPI-Âge médian ": "Âge médian mondial",
    "KPI-Âge médian mondial": "Âge médian mondial (2025)",
    "Top 10 des pays en décroissance démographique (2025)": "Plus fortes baisses de population (pays de plus d'1 M d'hab.)",
    "Top 10 – Croissance démographique 2025": "Plus fortes croissances (pays de plus d'1 M d'hab.)",
    "Top 10 – Croissance démographique 2025 (2)": "Plus fortes croissances (pays de plus d'1 M d'hab.)",
    "Urbanisation moyenne par continent": "Population urbaine par continent (2025)",
    "classement des pays par population (2025)": "Les 10 pays les plus peuplés en 2025",
    "Âge médian par continent": "Âge médian par continent (2025)",
    "🔼 Croissance démographique maximale": "Croissance la plus forte",
    "🔽 Décroissance démographique maximale": "Baisse la plus forte",
}
# Une couleur fixe par continent, la même dans tous les graphiques
COULEURS = {"Afrique": "#f47230", "Asie": "#257de0", "Europe": "#6a4ce2",
            "Amérique du Nord": "#00b894", "Amérique du Sud": "#f2a600", "Océanie": "#ee7fac"}
TYPES_BASE = {"[Population 2025]": "integer", "[Yearly Change]": "real", "[Median Age]": "real",
              "[Urban Pop %]": "real", "[Density (P/Km²)]": "integer", "[Fert. Rate]": "real",
              "[Land Area (Km²)]": "integer", "[Net Change]": "real", "[World Share]": "real",
              "[Migrants (net)]": "real"}
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿⬀-⯿️‍Æ]")


def formule_continent() -> str:
    d = pd.read_csv(RACINE / "donnees" / "population_2025_propre.csv")
    brut = pd.read_csv(RACINE / "donnees" / "population_2025_brut.csv")
    lignes = [f'WHEN "{p}" THEN "{c}"' for p, c in zip(brut["Country (or dependency)"], d["continent"])]
    return "CASE [Country (or dependency)]\n" + "\n".join(lignes) + '\nELSE "Non classé"\nEND'


def colonne(cle):
    nom, caption, dtype, role, typ, formule = NOUVEAUX_CHAMPS[cle]
    c = etree.Element("column", caption=caption, datatype=dtype, name=nom, role=role, type=typ)
    if cle in ("urb", "cro"):
        c.set("default-format", "p0.0%")
    elif cle == "age":
        c.set("default-format", "n#,##0.0;-#,##0.0")
    etree.SubElement(c, "calculation", {"class": "tableau", "formula": formule})
    return c


def remplacer_partout(element, ancien, nouveau):
    for e in element.iter():
        for k, v in e.attrib.items():
            if ancien in v:
                e.set(k, v.replace(ancien, nouveau))
        if e.text and ancien in e.text:
            e.text = e.text.replace(ancien, nouveau)


def main(origine, sortie):
    arbre = etree.parse(origine)
    r = arbre.getroot()
    ds = next(d for d in r.find("datasources") if d.get("name", "").startswith("federated"))
    densite = next(c for c in ds.findall("column") if c.get("name") == DENSITE_PONDEREE)

    # 1. Continent complet partout où la formule apparaît
    nouvelle = formule_continent()
    n = 0
    for calc in r.iter("calculation"):
        f = calc.get("formula", "")
        if f.startswith("IF [Country (or dependency)] IN") and '"Oceania"' in f:
            calc.set("formula", nouvelle)
            n += 1
    print("formules Continent remplacées :", n)

    # Nouveaux champs calculés et libellés français dans la source de données
    position = list(ds).index(ds.findall("column")[-1]) + 1
    for cle in NOUVEAUX_CHAMPS:
        ds.insert(position, colonne(cle))
        position += 1
    existants = {c.get("name"): c for c in ds.findall("column")}
    position = list(ds).index(ds.findall("column")[0])
    for nom, caption in LIBELLES.items():
        if nom in existants:
            existants[nom].set("caption", caption)
        else:
            ds.insert(position, etree.Element("column", caption=caption, datatype=TYPES_BASE[nom], name=nom,
                                              role="measure", type="quantitative"))
    densite.set("caption", "Densité pondérée (hab./km²)")
    densite.set("default-format", "n#,##0")

    # Couleurs des continents identiques partout
    style = ds.find("style/style-rule")
    noms_continent = [c.get("name") for c in ds.findall("column")
                      if c.find("calculation") is not None and "CASE [Country" in c.find("calculation").get("formula", "")]
    for enc in list(style.findall("encoding")):
        if enc.get("field") in {f"[none:{n[1:-1]}:nk]" for n in noms_continent}:
            style.remove(enc)
    for nom in noms_continent:
        enc = etree.SubElement(style, "encoding", attr="color", field=f"[none:{nom[1:-1]}:nk]", type="palette")
        for cont, couleur in COULEURS.items():
            etree.SubElement(etree.SubElement(enc, "map", to=couleur), "bucket").text = f'"{cont}"' 
    for dep in r.iter("datasource-dependencies"):
        for c in dep.findall("column"):
            if c.get("name") in LIBELLES:
                c.set("caption", LIBELLES[c.get("name")])

    feuilles = {w.get("name"): w for w in r.iter("worksheet")}

    # 2. Moyennes pondérées
    for nom_feuille, remplacements in REMPLACEMENTS.items():
        w = feuilles[nom_feuille]
        dep = w.find(".//datasource-dependencies")
        for ancien, cle in remplacements.items():
            if cle == "dens":
                nom_champ, defn = DENSITE_PONDEREE, densite
            else:
                nom_champ, defn = NOUVEAUX_CHAMPS[cle][0], colonne(cle)
            instance = f"[usr:{nom_champ[1:-1]}:qk]"
            for ci in dep.findall("column-instance"):
                if ci.get("name") == ancien:
                    dep.remove(ci)
            remplacer_partout(w.find("table"), ancien, instance)
            if not any(c.get("name") == nom_champ for c in dep.findall("column")):
                dep.insert(0, etree.fromstring(etree.tostring(defn)))
            etree.SubElement(dep, "column-instance", column=nom_champ, derivation="User",
                             name=instance, pivot="key", type="quantitative")

    # 3. Filtre de contexte « plus d'un million d'habitants »
    nom_1m = NOUVEAUX_CHAMPS["1m"][0]
    inst_1m = f"[none:{nom_1m[1:-1]}:nk]"
    ns_user = "http://www.tableausoftware.com/xml/user"
    for nom_feuille in FILTRE_1M:
        w = feuilles[nom_feuille]
        view = w.find("table/view")
        dep = view.find("datasource-dependencies")
        dep.insert(0, colonne("1m"))
        etree.SubElement(dep, "column-instance", column=nom_1m, derivation="None",
                         name=inst_1m, pivot="key", type="nominal")
        filtre = etree.Element("filter", {"class": "categorical", "column": f"{DS}.{inst_1m}", "context": "true"})
        etree.SubElement(filtre, "groupfilter", {
            "function": "member", "level": inst_1m, "member": "true",
            f"{{{ns_user}}}ui-domain": "database", f"{{{ns_user}}}ui-enumeration": "inclusive",
            f"{{{ns_user}}}ui-marker": "enumerate"})
        apres = view.findall("filter")
        index = list(view).index(apres[-1]) + 1 if apres else list(view).index(dep) + 1
        view.insert(index, filtre)
        slices = view.find("slices")
        if slices is None:
            slices = etree.Element("slices")
            view.insert(list(view).index(filtre) + 1, slices)
        etree.SubElement(slices, "column").text = f"{DS}.{inst_1m}"

    # 4. Titres : réécrits en entier ; autres textes : sans emojis ni chevrons
    for nom_feuille, titre in TITRES.items():
        runs = list(feuilles[nom_feuille].find("layout-options/title").iter("run"))
        porteur = next((r_ for r_ in runs if r_.text and len(EMOJI.sub("", r_.text).strip("<> \n")) > 2), runs[0])
        for r_ in runs:
            r_.text = titre if r_ is porteur else ""
    for run in r.iter("run"):
        if run.text:
            t = EMOJI.sub("", run.text).replace("<", "").replace(">", "")
            if t != run.text:
                # Un morceau qui ne contenait qu'un emoji ou un chevron disparaît ;
                # sinon on retire les espaces laissés au début.
                t = "" if not t.strip() else t.lstrip(" ")
            run.text = t
    for d in r.iter("dashboard"):
        if d.get("name") in PIEDS:
            for run in d.iter("run"):
                if run.text and "Répartition et indicateurs clés" in run.text:
                    run.text = PIEDS[d.get("name")]

    arbre.write(sortie, encoding="utf-8", xml_declaration=True)
    print("écrit :", sortie)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

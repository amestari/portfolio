"""Corrige le classeur Tableau d'origine (.twb) sans passer par l'interface.

Usage : python src/corriger_tableau.py ORIGINE.twb SORTIE.twb

1. Titres réécrits (fautes, emojis, chevrons, balises <Sheet Name> cassées).
2. Libellés et valeurs en français (champs, genres, Oui/Non, niveaux de santé mentale).
3. Nombres arrondis : une décimale pour les heures, deux pour le stress.
4. Tranches d'âge dans l'ordre des âges, santé mentale de « Mauvaise » à « Excellente »
   avec un dégradé de couleurs ordonné.
5. Graphiques mal construits :
   - nuages de points tracés sur 5 moyennes : un point par répondant ;
   - carte de chaleur en fines rayures : classes de 1 h de sommeil et 2 h d'écran ;
   - indice d'équilibre : ratio des totaux au lieu de la moyenne des ratios, sans %.
6. Indicateurs : « santé mentale moyenne » (moyenne de catégories) remplacée par la part
   des répondants en bonne ou excellente santé mentale ; les scores composites renommés
   avec leur vraie échelle.
"""
USER_NS = "http://www.tableausoftware.com/xml/user"
import re
import sys

from lxml import etree

DS = "[federated.079rhih0e51n4913gnj0h1pza5d6]"
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿⬀-⯿⏩-⏿️‍Æ]")
# Dans les étiquettes, « Æ » marque un saut de paragraphe : on ne le retire pas
EMOJI_SEUL = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u23E9-\u23FF\uFE0F\u200D]")

TITRES = {
    "Accès soutient psychologique global": "Accès à un soutien psychologique",
    "Accès soutient psychologique/Genre": "Accès à un soutien psychologique, par genre",
    "Carte de chaleur": "Stress moyen selon le sommeil et le temps d'écran",
    "Corrélation entre temps d’écran et santé mentale": "Temps d'écran et santé mentale (un point par répondant)",
    "Gaming vs Sommeil": "Jeu vidéo et sommeil (un point par répondant)",
    "Indice d’équilibre numérique par âge": "Heures de sommeil par heure d'écran, par âge",
    "KPI ": "Indicateurs principaux",
    "KPI - Gaming moyen": "Jeu vidéo (h/jour)",
    "KPI - Réseaux sociaux moyen": "Réseaux sociaux (h/jour)",
    "KPI - Sommeil moyen": "Sommeil (h/nuit)",
    "KPI - Temps d’écran moyen": "Temps d'écran (h/jour)",
    "KPI Sommeil moyen": "Sommeil (h/nuit)",
    "KPI —Score global de bien-être": "Indice composite de bien-être (1,6 à 4,9)",
    "KPI-Santé mentale moyenne": "Bonne ou excellente santé mentale",
    "KPI-Score d’usage numérique global": "Indice d'usage numérique",
    "KPI-stress moyen": "Stress moyen (1 à 3)",
    "Répondants/Genre": "Répartition des répondants par genre",
    "Score global d’usage numérique par âge": "Indice d'usage numérique par tranche d'âge",
    "Temps d’écran par âge": "Temps d'écran par tranche d'âge (h/jour)",
    "répartition âge": "Répartition des répondants par âge",
    "réseaux sociaux par âge": "Réseaux sociaux par tranche d'âge (h/jour)",
    "santé mental par genre": "Santé mentale par genre",
    "stress moyen par genre": "Stress moyen par genre",
    "stress moyen par âge": "Stress moyen par tranche d'âge (1 à 3)",
}

# Libellé, format par défaut
CHAMPS = {
    "[Gender]": ("Genre", None),
    "[Support_Systems_Access]": ("Soutien psychologique", None),
    "[Mental_Health_Status]": ("Santé mentale", None),
    "[Stress_Level]": ("Niveau de stress", None),
    "[User_ID]": ("Répondant", None),
    "[Screen_Time_Hours]": ("Temps d'écran (h/jour)", "n#,##0.0;-#,##0.0"),
    "[Sleep_Hours]": ("Sommeil (h/nuit)", "n#,##0.0;-#,##0.0"),
    "[Gaming_Hours]": ("Jeu vidéo (h/jour)", "n#,##0.0;-#,##0.0"),
    "[Social_Media_Usage_Hours]": ("Réseaux sociaux (h/jour)", "n#,##0.0;-#,##0.0"),
    "[Physical_Activity_Hours]": ("Activité physique (h)", "n#,##0.0;-#,##0.0"),
    "[Technology_Usage_Hours]": ("Usage technologique (h/jour)", "n#,##0.0;-#,##0.0"),
    "[Age]": ("Âge", None),
    "[Age (groupe)]": ("Tranche d'âge", None),
    "[Age (groupe) (copie)_6891422291521871872]": ("Tranches d'âge", None),
    "[Age (groupe) (copie 2)_6899796172091473920]": ("Classe d'âge", None),
    "[Age (groupe) (copie 3)_6923932651547766785]": ("Âge (tranche)", None),
    "[Age (groupe) (copie 4)_6933150957049171968]": ("Âge par tranche", None),
    "[Calculation_6440077164209553411]": ("Stress (1 à 3)", "n#,##0.00;-#,##0.00"),
    "[Calculation_6440077164210569220]": ("Stress moyen", "n#,##0.00;-#,##0.00"),
    "[Calculation_14988610441289807]": ("Santé mentale (1 à 4)", "n#,##0.0;-#,##0.0"),
    "[Calculation_14988610441814096]": ("Indice composite de bien-être (inclut le sommeil)", "n#,##0.0;-#,##0.0"),
    "[Calculation_6873337524255465472]": ("Indice d'usage", "n#,##0.0;-#,##0.0"),
    "[Calculation_6440077164209283073]": ("Âge moyen", "n#,##0.0;-#,##0.0"),
    "[Calculation_6440077164209434626]": ("Temps d'écran moyen", "n#,##0.0;-#,##0.0"),
    "[Calculation_6923932651547078656]": ("Sommeil par heure d'écran", "n#,##0.00;-#,##0.00"),
    "[Sleep Hours (classe)]": ("Sommeil (classes de 1 h)", None),
    "[Screen Time Hours (classe)]": ("Temps d'écran (classes de 2 h)", None),
}
ALIAS = {
    "[Gender]": {"Male": "Homme", "Female": "Femme", "Other": "Autre"},
    "[Support_Systems_Access]": {"Yes": "Oui", "No": "Non"},
    "[Mental_Health_Status]": {"Poor": "Mauvaise", "Fair": "Moyenne", "Good": "Bonne", "Excellent": "Excellente"},
    "[Stress_Level]": {"Low": "Faible", "Medium": "Moyen", "High": "Élevé"},
}
SANTE_ORDRE = ["Poor", "Fair", "Good", "Excellent"]
SANTE_COULEURS = {"Poor": "#c2410c", "Fair": "#f4a261", "Good": "#84b9f3", "Excellent": "#2370cd"}

PART_SANTE = ("[Calculation_900000000000000101]", "Part en bonne ou excellente santé mentale",
              'SUM(IF [Mental_Health_Status] = "Good" OR [Mental_Health_Status] = "Excellent" THEN 1 ELSE 0 END)\n'
              "/ COUNT([User_ID])")


def remplacer_partout(element, ancien, nouveau):
    for e in element.iter():
        for k, v in e.attrib.items():
            if ancien in v:
                e.set(k, v.replace(ancien, nouveau))
        if e.text and ancien in e.text:
            e.text = e.text.replace(ancien, nouveau)


def colonne_calcul(nom, caption, formule, fmt):
    c = etree.Element("column", caption=caption, datatype="real", name=nom, role="measure",
                      type="quantitative")
    c.set("default-format", fmt)
    etree.SubElement(c, "calculation", {"class": "tableau", "formula": formule})
    return c


def remplacer_mesure(feuille, ancien_instance, nom, definition):
    """Remplace une mesure agrégée (avg:...) par un champ calculé déjà agrégé (usr:...)."""
    dep = feuille.find(".//datasource-dependencies")
    nouvelle = f"[usr:{nom[1:-1]}:qk]"
    for ci in dep.findall("column-instance"):
        if ci.get("name") == ancien_instance:
            dep.remove(ci)
    remplacer_partout(feuille.find("table"), ancien_instance, nouvelle)
    for c in dep.findall("column"):
        if c.get("name") == nom:
            dep.remove(c)
    dep.insert(0, etree.fromstring(etree.tostring(definition)))
    etree.SubElement(dep, "column-instance", column=nom, derivation="User", name=nouvelle,
                     pivot="key", type="quantitative")


def main(origine, sortie):
    arbre = etree.parse(origine)
    r = arbre.getroot()
    ds = next(d for d in r.find("datasources") if d.get("name", "").startswith("federated"))
    feuilles = {w.get("name"): w for w in r.iter("worksheet")}
    colonnes = {c.get("name"): c for c in ds.findall("column")}

    # 2-3. Libellés, formats et alias, dans la source et dans chaque feuille
    for nom, (caption, fmt) in CHAMPS.items():
        cibles = [colonnes.get(nom)] + [c for dep in r.iter("datasource-dependencies")
                                         for c in dep.findall("column") if c.get("name") == nom]
        for c in filter(lambda x: x is not None, cibles):
            c.set("caption", caption)
            if fmt:
                c.set("default-format", fmt)
    for nom, valeurs in ALIAS.items():
        c = colonnes[nom]
        for ancien in c.findall("aliases"):
            c.remove(ancien)
        alias = etree.Element("aliases")
        for cle, valeur in valeurs.items():
            etree.SubElement(alias, "alias", key=f'"{cle}"', value=valeur)
        c.insert(0, alias)

    # 4. Ordre des tranches d'âge : on retire les tris par valeur
    for nom in ("répartition âge", "stress moyen par âge", "stress moyen par genre"):
        for tri in feuilles[nom].findall(".//computed-sort"):
            tri.getparent().remove(tri)

    # Santé mentale : ordre et couleurs de « Mauvaise » à « Excellente »
    w = feuilles["santé mental par genre"]
    view = w.find("table/view")
    tri = etree.Element("manual-sort", column=f"{DS}.[none:Mental_Health_Status:nk]", direction="ASC")
    dico = etree.SubElement(tri, "dictionary")
    for v in SANTE_ORDRE:
        etree.SubElement(dico, "bucket").text = f'"{v}"'
    slices = view.find("slices")
    (view.insert(list(view).index(slices), tri) if slices is not None else view.append(tri))
    style = ds.find("style/style-rule[@element='mark']")
    if style is None:
        st = ds.find("style")
        if st is None:
            st = etree.SubElement(ds, "style")
        style = etree.SubElement(st, "style-rule", element="mark")
    for enc in list(style.findall("encoding")):
        if enc.get("field") == "[none:Mental_Health_Status:nk]":
            style.remove(enc)
    enc = etree.SubElement(style, "encoding", attr="color", field="[none:Mental_Health_Status:nk]", type="palette")
    for v, couleur in SANTE_COULEURS.items():
        etree.SubElement(etree.SubElement(enc, "map", to=couleur), "bucket").text = f'"{v}"'

    # 5a. Nuages de points : un point par répondant (mesures désagrégées)
    for nom in ("Gaming vs Sommeil", "Corrélation entre temps d’écran et santé mentale"):
        view = feuilles[nom].find("table/view")
        agg = view.find("aggregation")
        if agg is None:
            agg = etree.SubElement(view, "aggregation")
        agg.set("value", "false")

    # 5b. Carte de chaleur : classes lisibles
    for nom, taille in (("[Sleep Hours (classe)]", "1"), ("[Screen Time Hours (classe)]", "2")):
        for col in r.iter("column"):
            if col.get("name") == nom and col.find("calculation") is not None:
                col.find("calculation").set("size", taille)

    # 5c. Indice d'équilibre : ratio des totaux, formaté en nombre
    indice = colonnes["[Calculation_6923932651547078656]"]
    indice.find("calculation").set("formula", "SUM([Sleep_Hours]) / SUM([Screen_Time_Hours])")
    for col in r.iter("column"):
        if col.get("name") == "[Calculation_6923932651547078656]" and col.find("calculation") is not None:
            col.find("calculation").set("formula", "SUM([Sleep_Hours]) / SUM([Screen_Time_Hours])")
    w = feuilles["Indice d’équilibre numérique par âge"]
    remplacer_mesure(w, "[avg:Calculation_6923932651547078656:qk]", "[Calculation_6923932651547078656]", indice)
    for f in w.iter("format"):
        if f.get("attr") == "text-format" and "Calculation_6923932651547078656" in f.get("field", ""):
            f.set("value", "n#,##0.00;-#,##0.00")

    # 6. Part en bonne ou excellente santé mentale
    nom, caption, formule = PART_SANTE
    part = colonne_calcul(nom, caption, formule, "p0%")
    ds.insert(list(ds).index(ds.findall("column")[-1]) + 1, part)
    remplacer_mesure(feuilles["KPI-Santé mentale moyenne"], "[avg:Calculation_14988610441289807:qk]", nom, part)

    # 1. Titres de feuilles, puis textes des tableaux de bord
    for nom_feuille, titre in TITRES.items():
        t = feuilles[nom_feuille].find("layout-options/title")
        if t is None:
            continue
        runs = list(t.iter("run"))
        porteur = next((x for x in runs if x.text and len(EMOJI.sub("", x.text).strip("<> \n")) > 2), runs[0])
        for x in runs:
            x.text = titre if x is porteur else ""
    for d in r.iter("dashboard"):
        for run in d.iter("run"):
            if run.text:
                t = EMOJI.sub("", run.text).replace("<", "").replace(">", "")
                if t != run.text:
                    t = "" if not t.strip() else t.lstrip(" ")
                run.text = t

    # Étiquettes à l'intérieur des feuilles : emojis retirés, balises de champ <...> conservées
    for w in r.iter("worksheet"):
        for run in w.iter("run"):
            if run.text and EMOJI_SEUL.search(run.text):
                run.text = EMOJI_SEUL.sub("", run.text).lstrip(" ")
    # Titres de légendes et de filtres personnalisés
    for f in r.iter("format"):
        if f.get("attr") in ("title", "color") and (f.get("value") or "").strip() in ("Gender", "tranche Age", "Age (groupe)"):
            nouveau = "Genre" if f.get("value").strip() == "Gender" else "Tranche d'âge"
            f.set("value", nouveau)
            for run in f.iter("run"):
                run.text = nouveau
    # Carte de chaleur : légende en français, carrés plus grands
    for f in r.iter("format"):
        if (f.get("value") or "").startswith("Moy. Stress_Level_num"):
            f.set("value", "Stress moyen (1 à 3)")
            for run in f.iter("run"):
                run.text = "Stress moyen (1 à 3)"
    for pane in feuilles["Carte de chaleur"].iter("pane"):
        regle = pane.find("style/style-rule[@element='mark']")
        if regle is not None:
            for ancien in regle.findall("format[@attr='size']"):
                regle.remove(ancien)
            etree.SubElement(regle, "format", attr="size", value="3.5")
    # Pied de page : la source est signalée comme synthétique
    for run in r.iter("run"):
        if run.text and "Technology Usage Survey (2025)" in run.text:
            run.text = run.text.replace("Survey (2025)", "Survey (2025), jeu de données synthétique")
    # Sélections enregistrées : le tableau de bord s'ouvrait filtré sur 18-25 ans
    for sel in list(r.iter("selection-collection")):
        sel.getparent().remove(sel)
    # Filtres d'action figés sur une valeur (dernier clic enregistré) : remis à « tout »
    for gf in r.iter("groupfilter"):
        if gf.get("function") == "member" and gf.get(f"{{{USER_NS}}}ui-action-filter"):
            gf.set("function", "level-members")
            del gf.attrib["member"]

    # Profil des répondants : le camembert global fait doublon avec les camemberts par genre
    GLOBAL = "Accès soutient psychologique global"
    PAR_GENRE = "Accès soutient psychologique/Genre"
    for a in list(r.iter("action")):
        src = a.find("source")
        if src is not None and src.get("worksheet") == GLOBAL:
            a.getparent().remove(a)
    for e in list(r.iter("worksheet", "window", "viewpoint", "thumbnail")):
        if e.get("name") == GLOBAL:
            e.getparent().remove(e)
    for z in list(r.iter("zone")):
        if z.get("name") == GLOBAL:
            if z.get("type-v2") == "color":
                z.set("name", PAR_GENRE)  # la légende Oui/Non reste, rattachée aux camemberts par genre
            else:
                z.getparent().remove(z)

    # Habitudes quotidiennes : légendes d'âge en double (les barres sont déjà nommées sur l'axe)
    for d in r.iter("dashboard"):
        if d.get("name") != "usage numérique":
            continue
        for z in list(d.iter("zone")):
            if z.get("type-v2") == "color" and z.get("name") in (
                "réseaux sociaux par âge", "Score global d’usage numérique par âge"):
                z.getparent().remove(z)
            # le graphique réseaux sociaux reprend la place libérée
            if z.get("name") == "réseaux sociaux par âge" and z.get("type-v2") is None and z.get("w") == "33279":
                z.set("w", "51944")

    arbre.write(sortie, encoding="utf-8", xml_declaration=True)
    print("écrit :", sortie)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

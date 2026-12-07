"""Nettoie le jeu de données Worldometer 2025 extrait du classeur Tableau.

Entrée  : donnees/population_2025_brut.csv (233 pays et territoires)
Sortie  : donnees/population_2025_propre.csv

Corrections apportées :
1. Continent renseigné pour les 233 pays. Le classeur d'origine ne classait
   que 62 pays et mettait les 171 autres dans « Other ».
2. Solde migratoire réparé : à l'import, le séparateur de milliers a été lu
   comme une virgule décimale (« -495,753 » est devenu -495.753 pour l'Inde).
3. Colonne « Plus de 1 M hab. » pour exclure les micro-territoires des
   classements (Tokelau, 2 608 habitants, était premier en croissance).
"""
from pathlib import Path

import pandas as pd
import pycountry_convert as pc

RACINE = Path(__file__).resolve().parent.parent
CONTINENTS = {"AF": "Afrique", "AS": "Asie", "EU": "Europe",
              "NA": "Amérique du Nord", "SA": "Amérique du Sud", "OC": "Océanie"}
# Noms que la bibliothèque ne reconnaît pas tels qu'écrits par Worldometer
A_LA_MAIN = {
    "DR Congo": "Afrique", "State of Palestine": "Asie", "Timor-Leste": "Asie",
    "Western Sahara": "Afrique", "Sao Tome & Principe": "Afrique",
    "St. Vincent & Grenadines": "Amérique du Nord", "U.S. Virgin Islands": "Amérique du Nord",
    "Faeroe Islands": "Europe", "Saint Kitts & Nevis": "Amérique du Nord",
    "Sint Maarten": "Amérique du Nord", "Caribbean Netherlands": "Amérique du Nord",
    "Saint Barthelemy": "Amérique du Nord", "Wallis & Futuna": "Océanie",
    "Saint Pierre & Miquelon": "Amérique du Nord", "Saint Helena": "Afrique", "Holy See": "Europe",
}
COLONNES = {
    "Country (or dependency)": "pays", "Population 2025": "population",
    "Yearly Change": "croissance_annuelle", "Net Change": "variation_nette",
    "Density (P/Km²)": "densite", "Land Area (Km²)": "superficie_km2",
    "Migrants (net)": "solde_migratoire", "Fert. Rate": "fecondite",
    "Median Age": "age_median", "Urban Pop %": "part_urbaine", "World Share": "part_mondiale",
}


def continent(pays: str) -> str:
    if pays in A_LA_MAIN:
        return A_LA_MAIN[pays]
    nom = pays.split(" (")[0]  # « Czech Republic (Czechia) » -> « Czech Republic »
    code = pc.country_name_to_country_alpha2(nom, cn_name_format="default")
    return CONTINENTS[pc.country_alpha2_to_continent_code(code)]


def reparer_migrants(v: float) -> float:
    # Un solde migratoire est un nombre entier de personnes : une valeur décimale
    # vient d'un séparateur de milliers mal lu (-495.753 -> -495 753).
    return v * 1000 if pd.notna(v) and v != int(v) else v


def main():
    df = pd.read_csv(RACINE / "donnees" / "population_2025_brut.csv").drop(columns="id")
    df = df.rename(columns=COLONNES)
    df["continent"] = df["pays"].map(continent)
    df["solde_migratoire"] = df["solde_migratoire"].map(reparer_migrants)
    df["plus_de_1M"] = df["population"] >= 1_000_000
    df.to_csv(RACINE / "donnees" / "population_2025_propre.csv", index=False)
    print(df["continent"].value_counts().to_string())
    print("pays de plus de 1 M d'habitants :", int(df["plus_de_1M"].sum()))


if __name__ == "__main__":
    main()

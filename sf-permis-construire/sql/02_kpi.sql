-- =============================================================
-- Permis de construire de San Francisco : 20 indicateurs
-- Prérequis : 01_vue_permis.sql (vue « permis »)
-- =============================================================


-- =============================================================
-- PARTIE 1 : VOLUME ET ACTIVITÉ
-- =============================================================

-- KPI 1 : nombre de permis et part de chaque type de travaux
SELECT
    permit_type_definition                                   AS type_travaux,
    COUNT(*)                                                 AS nb_permis,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2)       AS pct_total
FROM permis
WHERE permit_type_definition IS NOT NULL
GROUP BY permit_type_definition
ORDER BY nb_permis DESC;


-- KPI 2 : permis déposés par année et variation sur un an
-- Avant 2013 les données sont quasi vides (une ligne en 1901...).
WITH par_annee AS (
    SELECT EXTRACT(YEAR FROM date_depot)::INT AS annee, COUNT(*) AS nb_permis
    FROM permis
    WHERE date_depot IS NOT NULL
    GROUP BY 1
)
SELECT
    annee,
    nb_permis,
    nb_permis - LAG(nb_permis) OVER (ORDER BY annee) AS variation
FROM par_annee
WHERE annee BETWEEN 2013 AND 2024
ORDER BY annee;


-- KPI 3 : les 15 quartiers les plus actifs
SELECT
    neighborhoods_analysis_boundaries   AS quartier,
    COUNT(*)                            AS nb_permis,
    ROUND(AVG(estimated_cost))          AS cout_estime_moyen
FROM permis
WHERE neighborhoods_analysis_boundaries IS NOT NULL
GROUP BY 1
ORDER BY nb_permis DESC
LIMIT 15;


-- KPI 4 : saisonnalité des dépôts (moyenne mensuelle par an)
SELECT
    EXTRACT(MONTH FROM date_depot)::INT                       AS num_mois,
    TO_CHAR(MIN(date_depot), 'FMMonth')                       AS mois,
    COUNT(*)                                                  AS nb_total,
    ROUND(COUNT(*)::NUMERIC
          / COUNT(DISTINCT EXTRACT(YEAR FROM date_depot)))    AS moyenne_par_an
FROM permis
WHERE EXTRACT(YEAR FROM date_depot) BETWEEN 2013 AND 2024
GROUP BY 1
ORDER BY 1;


-- =============================================================
-- PARTIE 2 : LES COÛTS
-- =============================================================

-- KPI 5 : coût moyen, minimum, maximum et médian par type
SELECT
    permit_type_definition                                    AS type_travaux,
    COUNT(*)                                                  AS nb_permis,
    ROUND(AVG(estimated_cost))                                AS cout_moyen,
    MIN(estimated_cost)                                       AS cout_min,
    MAX(estimated_cost)                                       AS cout_max,
    ROUND(PERCENTILE_CONT(0.5)
          WITHIN GROUP (ORDER BY estimated_cost)::NUMERIC)    AS cout_median
FROM permis
WHERE estimated_cost > 0
GROUP BY 1
ORDER BY cout_moyen DESC;


-- KPI 6 : les coûts estimés sont-ils tenus ?
-- On compare le coût révisé au coût estimé. Les estimations de
-- moins de 1 000 $ (souvent « 1 $ » saisi par défaut) sont écartées :
-- elles font exploser les pourcentages. On donne l'écart médian en %,
-- plus robuste que la moyenne.
SELECT
    permit_type_definition                                    AS type_travaux,
    COUNT(*)                                                  AS nb_permis_revises,
    ROUND(AVG(revised_cost - estimated_cost))                 AS ecart_moyen,
    ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (
          ORDER BY (revised_cost - estimated_cost) / estimated_cost * 100
    )::NUMERIC, 1)                                            AS ecart_median_pct,
    COUNT(*) FILTER (WHERE revised_cost > estimated_cost)     AS nb_depassements,
    COUNT(*) FILTER (WHERE revised_cost < estimated_cost)     AS nb_economies,
    ROUND(COUNT(*) FILTER (WHERE revised_cost > estimated_cost)
          * 100.0 / COUNT(*), 1)                              AS pct_depassements
FROM permis
WHERE estimated_cost >= 1000
  AND revised_cost > 0
GROUP BY 1
ORDER BY ecart_moyen DESC;


-- KPI 7 : les 10 permis les plus chers
SELECT
    permit_number,
    permit_type_definition                                    AS type_travaux,
    neighborhoods_analysis_boundaries                         AS quartier,
    CONCAT_WS(' ', street_number, street_name)                AS adresse,
    estimated_cost,
    revised_cost,
    current_status                                            AS statut
FROM permis
WHERE estimated_cost IS NOT NULL
ORDER BY estimated_cost DESC
LIMIT 10;


-- KPI 8 : montant total des travaux par quartier
SELECT
    neighborhoods_analysis_boundaries                         AS quartier,
    COUNT(*)                                                  AS nb_permis,
    SUM(estimated_cost)                                       AS cout_total_estime,
    SUM(revised_cost)                                         AS cout_total_revise,
    ROUND(AVG(estimated_cost))                                AS cout_moyen
FROM permis
WHERE neighborhoods_analysis_boundaries IS NOT NULL
  AND estimated_cost IS NOT NULL
GROUP BY 1
ORDER BY cout_total_estime DESC;


-- =============================================================
-- PARTIE 3 : DÉLAIS ET STATUTS
-- =============================================================

-- KPI 9 : délai entre dépôt et délivrance, par type de travaux
SELECT
    permit_type_definition                                    AS type_travaux,
    COUNT(*)                                                  AS nb_permis,
    ROUND(AVG(delai_jours))                                   AS delai_moyen_jours,
    MIN(delai_jours)                                          AS delai_min_jours,
    MAX(delai_jours)                                          AS delai_max_jours,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY delai_jours)  AS delai_median_jours
FROM permis
WHERE delai_jours IS NOT NULL
GROUP BY 1
ORDER BY delai_moyen_jours DESC;


-- KPI 10 : répartition des permis par statut actuel
SELECT
    current_status                                            AS statut,
    COUNT(*)                                                  AS nb_permis,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2)        AS pct_total
FROM permis
WHERE current_status IS NOT NULL
GROUP BY 1
ORDER BY nb_permis DESC;


-- KPI 11 : permis expirés ou annulés sans achèvement (projets abandonnés)
SELECT
    permit_type_definition                                    AS type_travaux,
    COUNT(*)                                                  AS nb_abandons,
    ROUND(AVG(estimated_cost))                                AS cout_moyen
FROM permis
WHERE current_status IN ('expired', 'cancelled')
  AND date_achevement IS NULL
GROUP BY 1
ORDER BY nb_abandons DESC;


-- KPI 12 : délai moyen par district
SELECT
    supervisor_district                                       AS district,
    COUNT(*)                                                  AS nb_permis,
    ROUND(AVG(delai_jours))                                   AS delai_moyen_jours,
    ROUND(AVG(estimated_cost))                                AS cout_moyen
FROM permis
WHERE supervisor_district IS NOT NULL
  AND delai_jours IS NOT NULL
GROUP BY 1
ORDER BY delai_moyen_jours DESC;


-- =============================================================
-- PARTIE 4 : USAGE DES BÂTIMENTS ET TYPE DE CONSTRUCTION
-- =============================================================

-- KPI 13 : changements d'usage les plus fréquents
SELECT
    existing_use                                              AS usage_avant,
    proposed_use                                              AS usage_apres,
    COUNT(*)                                                  AS nb_changements
FROM permis
WHERE existing_use <> proposed_use       -- exclut aussi les NULL
GROUP BY 1, 2
ORDER BY nb_changements DESC
LIMIT 20;


-- KPI 14 : part des permis qui ajoutent des étages
-- Peu de lignes renseignent les deux colonnes : résultat indicatif.
SELECT
    permit_type_definition                                    AS type_travaux,
    COUNT(*)                                                  AS nb_permis,
    COUNT(*) FILTER (WHERE number_of_proposed_stories
                         > number_of_existing_stories)        AS nb_avec_etages_en_plus,
    ROUND(COUNT(*) FILTER (WHERE number_of_proposed_stories
                               > number_of_existing_stories)
          * 100.0 / COUNT(*), 2)                              AS taux_pct
FROM permis
WHERE number_of_existing_stories IS NOT NULL
  AND number_of_proposed_stories IS NOT NULL
GROUP BY 1
ORDER BY taux_pct DESC;


-- KPI 15 : répartition par type de construction existant
SELECT
    existing_construction_type_description                    AS type_construction,
    COUNT(*)                                                  AS nb_permis,
    ROUND(AVG(estimated_cost))                                AS cout_moyen,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2)        AS pct_total
FROM permis
WHERE existing_construction_type_description IS NOT NULL
GROUP BY 1
ORDER BY nb_permis DESC;


-- KPI 16 : logements gagnés par quartier (la ville se densifie-t-elle ?)
SELECT
    neighborhoods_analysis_boundaries                         AS quartier,
    SUM(existing_units)                                       AS unites_existantes,
    SUM(proposed_units)                                       AS unites_proposees,
    SUM(proposed_units - existing_units)                      AS gain_unites,
    ROUND(SUM(proposed_units - existing_units) * 100.0
          / NULLIF(SUM(existing_units), 0), 2)                AS taux_densification_pct
FROM permis
WHERE existing_units IS NOT NULL
  AND proposed_units IS NOT NULL
  AND neighborhoods_analysis_boundaries IS NOT NULL
GROUP BY 1
ORDER BY gain_unites DESC
LIMIT 15;


-- =============================================================
-- PARTIE 5 : LES ACTEURS (jointure avec building_contacts)
-- =============================================================

-- KPI 17 : nombre de permis par rôle de contact
SELECT
    role,
    COUNT(DISTINCT permit_number)                             AS nb_permis,
    COUNT(*)                                                  AS nb_contacts
FROM building_contacts
WHERE role IS NOT NULL
GROUP BY role
ORDER BY nb_permis DESC;


-- KPI 18 : les 15 entreprises les plus présentes
-- Le coût moyen est calculé une fois par permis : avec une jointure
-- directe, un permis à plusieurs adresses ou plusieurs rôles pour la
-- même entreprise pesait plusieurs fois dans la moyenne.
WITH cout_par_permis AS (
    SELECT permit_number, MAX(estimated_cost) AS cout
    FROM permis
    GROUP BY permit_number
),
contacts AS (
    SELECT TRIM(firm_name) AS entreprise, permit_number, role
    FROM building_contacts
    WHERE NULLIF(TRIM(firm_name), '') IS NOT NULL
),
roles AS (
    SELECT entreprise, COUNT(DISTINCT role) AS nb_roles
    FROM contacts
    GROUP BY entreprise
),
projets AS (
    SELECT DISTINCT entreprise, permit_number
    FROM contacts
)
SELECT
    pj.entreprise,
    COUNT(*)                                                  AS nb_permis,
    r.nb_roles,
    ROUND(AVG(cp.cout))                                       AS cout_moyen_projets
FROM projets pj
JOIN cout_par_permis cp USING (permit_number)
JOIN roles r            USING (entreprise)
GROUP BY pj.entreprise, r.nb_roles
ORDER BY nb_permis DESC
LIMIT 15;


-- KPI 19 : nombre moyen de contacts par permis, selon le type
WITH contacts_par_permis AS (
    SELECT permit_number, COUNT(*) AS nb_contacts
    FROM building_contacts
    GROUP BY permit_number
)
SELECT
    p.permit_type_definition                                  AS type_travaux,
    COUNT(*)                                                  AS nb_permis,
    COALESCE(SUM(c.nb_contacts), 0)                           AS nb_contacts,
    ROUND(COALESCE(SUM(c.nb_contacts), 0)::NUMERIC / COUNT(*), 2)
                                                              AS contacts_par_permis,
    ROUND(AVG(p.estimated_cost))                              AS cout_moyen
FROM permis p
LEFT JOIN contacts_par_permis c USING (permit_number)
GROUP BY 1
ORDER BY contacts_par_permis DESC;


-- KPI 20 : permis sans aucun contact renseigné (qualité des données)
-- NOT EXISTS plutôt que LEFT JOIN + COUNT(*) : avec la jointure, un
-- permis à 3 contacts comptait 3 fois au dénominateur et le taux
-- était sous-estimé (60 % annoncé au lieu de 72 % pour les travaux
-- de rénovation).
SELECT
    p.permit_type_definition                                  AS type_travaux,
    COUNT(*)                                                  AS nb_permis,
    COUNT(*) FILTER (WHERE NOT EXISTS (
        SELECT 1 FROM building_contacts c
        WHERE c.permit_number = p.permit_number))             AS nb_sans_contact,
    ROUND(COUNT(*) FILTER (WHERE NOT EXISTS (
        SELECT 1 FROM building_contacts c
        WHERE c.permit_number = p.permit_number))
          * 100.0 / COUNT(*), 1)                              AS taux_sans_contact_pct
FROM permis p
GROUP BY 1
ORDER BY taux_sans_contact_pct DESC;

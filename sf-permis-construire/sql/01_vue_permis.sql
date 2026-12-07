-- =============================================================
-- Permis de construire de San Francisco : préparation
-- PostgreSQL
--
-- Les dates de building_permits ont été importées en TEXT
-- (format ISO « 2016-06-14T00:00:00.000 »). Plutôt que de répéter
-- TO_TIMESTAMP dans chaque requête, on les convertit une seule fois
-- dans une vue. Toutes les requêtes d'analyse lisent cette vue.
-- =============================================================

CREATE OR REPLACE FUNCTION vers_date(t TEXT)
RETURNS DATE
LANGUAGE sql IMMUTABLE AS $$
    SELECT TO_TIMESTAMP(NULLIF(t, ''), 'YYYY-MM-DD"T"HH24:MI:SS.MS')::DATE
$$;

CREATE OR REPLACE VIEW permis AS
SELECT
    p.*,
    vers_date(p.filed_date)     AS date_depot,
    vers_date(p.issued_date)    AS date_delivrance,
    vers_date(p.completed_date) AS date_achevement,
    -- Une soustraction de deux DATE donne directement un nombre de jours :
    -- plus besoin d'EXTRACT(EPOCH ...) / 86400.
    -- NULL si une date manque ou si la délivrance précède le dépôt
    -- (erreurs de saisie).
    CASE
        WHEN vers_date(p.issued_date) >= vers_date(p.filed_date)
        THEN vers_date(p.issued_date) - vers_date(p.filed_date)
    END AS delai_jours
FROM building_permits p;

-- Remarque : permit_number n'est pas unique. Un même permis peut
-- couvrir plusieurs adresses (une ligne par adresse). Les comptages
-- « nb_permis » ci-dessous comptent donc des lignes permis × adresse,
-- comme dans l'analyse d'origine.

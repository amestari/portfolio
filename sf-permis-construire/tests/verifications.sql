-- Vérifications sur le jeu synthétique (jeu_test.sql).
-- Chaque bloc lève une erreur si une correction ne tient pas.

DO $$
BEGIN
    -- Délivrance avant dépôt : délai inconnu, pas négatif
    ASSERT (SELECT delai_jours FROM permis WHERE permit_number = 'P4') IS NULL,
        'P4 : le délai devrait être NULL';
    -- Date vide : pas d'erreur de conversion, NULL
    ASSERT (SELECT date_delivrance FROM permis WHERE permit_number = 'P5') IS NULL,
        'P5 : la date vide devrait donner NULL';
    -- 365 jours entre le 20/06/2016 et le 20/06/2017
    ASSERT (SELECT MIN(delai_jours) FROM permis WHERE permit_number = 'P1') = 365,
        'P1 : délai attendu 365 jours';
END $$;

DO $$
DECLARE
    taux NUMERIC;
BEGIN
    -- KPI 20 : P1 (2 lignes, 3 contacts) ne doit pas gonfler le dénominateur.
    -- otc : P3 a un contact, P4 aucun -> 50 %
    SELECT ROUND(COUNT(*) FILTER (WHERE NOT EXISTS (
               SELECT 1 FROM building_contacts c WHERE c.permit_number = p.permit_number))
           * 100.0 / COUNT(*), 1)
    INTO taux
    FROM permis p WHERE permit_type_definition = 'otc alterations permit';
    ASSERT taux = 50.0, format('KPI 20 : taux otc attendu 50, obtenu %s', taux);
END $$;

DO $$
BEGIN
    -- KPI 6 : l'estimation à 1 $ (P3) est écartée
    ASSERT NOT EXISTS (
        SELECT 1 FROM permis
        WHERE estimated_cost >= 1000 AND revised_cost > 0
          AND permit_type_definition = 'otc alterations permit'),
        'KPI 6 : P3 aurait dû être exclu';
END $$;

\echo 'Toutes les vérifications passent.'

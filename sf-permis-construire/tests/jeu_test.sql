-- Petit jeu synthétique pour vérifier que les requêtes s'exécutent
-- et que les corrections donnent le résultat attendu.
-- Colonnes : uniquement celles utilisées par l'analyse, types de l'import d'origine.

DROP VIEW  IF EXISTS permis;
DROP TABLE IF EXISTS building_contacts;
DROP TABLE IF EXISTS building_permits;

CREATE TABLE building_permits (
    permit_number                          TEXT,
    permit_type_definition                 TEXT,
    filed_date                             TEXT,
    issued_date                            TEXT,
    completed_date                         TEXT,
    current_status                         TEXT,
    street_number                          TEXT,
    street_name                            TEXT,
    neighborhoods_analysis_boundaries      TEXT,
    supervisor_district                    TEXT,
    estimated_cost                         NUMERIC,
    revised_cost                           NUMERIC,
    existing_use                           TEXT,
    proposed_use                           TEXT,
    number_of_existing_stories             NUMERIC,
    number_of_proposed_stories             NUMERIC,
    existing_units                         NUMERIC,
    proposed_units                         NUMERIC,
    existing_construction_type_description TEXT
);

CREATE TABLE building_contacts (
    id            SERIAL PRIMARY KEY,
    permit_number TEXT,
    role          TEXT,
    firm_name     TEXT
);

INSERT INTO building_permits VALUES
-- P1 : neuf, 2 adresses (même numéro), 3 contacts
('P1','new construction','2016-06-20T00:00:00.000','2017-06-20T00:00:00.000',NULL,'issued','49','South Van Ness','Mission','9',400000000,400000000,'vacant lot','apartments',0,10,0,120,'constr type 1'),
('P1','new construction','2016-06-20T00:00:00.000','2017-06-20T00:00:00.000',NULL,'issued','1500','Mission','Mission','9',400000000,400000000,'vacant lot','apartments',0,10,0,120,'constr type 1'),
-- P2 : rénovation sans contact, dépassement
('P2','additions alterations or repairs','2018-03-01T00:00:00.000','2018-04-10T00:00:00.000','2018-12-01T00:00:00.000','complete','10','Market','Marina','2',10000,15000,'1 family dwelling','2 family dwelling',2,3,1,2,'wood frame (5)'),
-- P3 : otc, coût estimé à 1 $ (doit être exclu du KPI 6), 1 contact
('P3','otc alterations permit','2018-08-15T00:00:00.000','2018-08-15T00:00:00.000',NULL,'expired','5','Howard','Marina','2',1,5000,NULL,NULL,NULL,NULL,NULL,NULL,'wood frame (5)'),
-- P4 : délivrance avant dépôt (erreur de saisie : délai NULL)
('P4','otc alterations permit','2019-01-10T00:00:00.000','2019-01-01T00:00:00.000',NULL,'cancelled','7','Folsom','Mission','9',2000,NULL,'office','retail sales',NULL,NULL,NULL,NULL,'constr type 3'),
-- P5 : date vide et ancienne ligne hors période
('P5','demolitions','1901-01-01T00:00:00.000','',NULL,'filed','1','Pine','Nob Hill','3',50000,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL);

INSERT INTO building_contacts (permit_number, role, firm_name) VALUES
('P1','contractor','Skyline Construction'),
('P1','architect','Skyline Construction'),
('P1','engineer','Gci, Inc'),
('P3','contractor',' Skyline Construction '),
('P9','contractor','Orphan Co');   -- contact sans permis correspondant

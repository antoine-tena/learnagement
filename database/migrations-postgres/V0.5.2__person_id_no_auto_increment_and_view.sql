-- Portage PostgreSQL 17 de V0.5.2__person_id_no_auto_increment_and_view.sql
-- (learnagement#T-71, ADR 0003). Les numéros de personnes sont attribués par l'API :
-- l'identité des trois tables est retirée, et la vue `account_id` réunit tous les
-- numéros (UNION ALL pour détecter les doublons éventuels).

ALTER TABLE LNM_etudiant ALTER COLUMN id_etudiant DROP IDENTITY IF EXISTS;
ALTER TABLE LNM_enseignant ALTER COLUMN id_enseignant DROP IDENTITY IF EXISTS;
ALTER TABLE LNM_administratif ALTER COLUMN id_administratif DROP IDENTITY IF EXISTS;

CREATE OR REPLACE VIEW account_id AS
SELECT id_etudiant AS id, 'LNM_etudiant' AS source_table
FROM LNM_etudiant
UNION ALL
SELECT id_enseignant AS id, 'LNM_enseignant' AS source_table
FROM LNM_enseignant
UNION ALL
SELECT id_administratif AS id, 'LNM_administratif' AS source_table
FROM LNM_administratif;

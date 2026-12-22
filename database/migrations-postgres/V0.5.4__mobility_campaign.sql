-- Portage PostgreSQL 17 de V0.5.4__mobility_campaign.sql (learnagement#T-112).
-- Une seule ligne : `wishes_closed_at` (UTC) vide, la saisie des vœux est ouverte.

CREATE TABLE IF NOT EXISTS MOB_campaign (
    id_campaign SMALLINT PRIMARY KEY,
    wishes_closed_at TIMESTAMP(0) DEFAULT NULL,
    wishes_closed_by INTEGER DEFAULT NULL
);

INSERT INTO MOB_campaign (id_campaign) VALUES (1) ON CONFLICT DO NOTHING;

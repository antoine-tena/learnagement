-- Alignement avec database/migrations/V0.5.0__migration_step_2_postgre.sql (learnagement#T-93 / T-39).
-- Noms de tables et colonnes sans accent ni pluriel pour PostgreSQL 17.

ALTER TABLE LNM_stage RENAME COLUMN "intitulé" TO intitule;

ALTER TABLE MOB_filiere_quotas RENAME TO MOB_filiere_quota;
ALTER TABLE MOB_filiere_quota RENAME COLUMN id_quota TO id_filiere_quota;
ALTER TABLE MOB_filiere_quota
    RENAME CONSTRAINT secondary_mob_filiere_quotas TO secondary_mob_filiere_quota;

ALTER TABLE MOB_wishes RENAME TO MOB_wish;
ALTER TABLE MOB_wish
    RENAME CONSTRAINT secondary_mob_wishes TO secondary_mob_wish;

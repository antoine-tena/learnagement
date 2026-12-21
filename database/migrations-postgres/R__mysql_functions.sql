-- Migration répétable Flyway : les fonctions MySQL que les requêtes de l'API emploient
-- (learnagement#T-39). Le même texte SQL s'exécute ainsi sur les deux moteurs.

-- DATE_FORMAT : les codes %Y %m %d %H %i %s ; « T » sépare la date de l'heure au format ISO.
CREATE OR REPLACE FUNCTION date_format(moment TIMESTAMP, mysql_format TEXT)
RETURNS TEXT
LANGUAGE sql
STABLE
AS $$
    SELECT to_char(moment,
        replace(replace(replace(replace(replace(replace(replace(mysql_format,
            'T', '"T"'), '%Y', 'YYYY'), '%m', 'MM'), '%d', 'DD'),
            '%H', 'HH24'), '%i', 'MI'), '%s', 'SS'));
$$;

-- LAST_INSERT_ID : le dernier numéro donné par une identité dans cette connexion.
CREATE OR REPLACE FUNCTION last_insert_id()
RETURNS BIGINT
LANGUAGE sql
VOLATILE
AS $$
    SELECT lastval();
$$;

-- ROUND(x, n) sur un réel : PostgreSQL n'arrondit à n décimales que les nombres exacts.
CREATE OR REPLACE FUNCTION round(value DOUBLE PRECISION, decimals INTEGER)
RETURNS DOUBLE PRECISION
LANGUAGE sql
IMMUTABLE
AS $$
    SELECT round(value::NUMERIC, decimals)::DOUBLE PRECISION;
$$;

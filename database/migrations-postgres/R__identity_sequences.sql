-- pgloader charge les identifiants sans avancer les séquences des colonnes IDENTITY (son option
-- « reset sequences » ne voit que les séquences de type SERIAL) : sans remise à niveau, la
-- première insertion après la copie bute sur un identifiant déjà pris.

CREATE OR REPLACE FUNCTION identity_sequence_states()
RETURNS TABLE (table_name TEXT, column_name TEXT, max_id BIGINT, next_id BIGINT)
LANGUAGE plpgsql
AS $$
DECLARE
    identity_column RECORD;
BEGIN
    FOR identity_column IN
        SELECT c.table_name, c.column_name FROM information_schema.columns c
        WHERE c.table_schema = current_schema() AND c.is_identity = 'YES'
    LOOP
        table_name := identity_column.table_name;
        column_name := identity_column.column_name;
        EXECUTE format('SELECT COALESCE(MAX(%I), 0) FROM %I', column_name, table_name)
            INTO max_id;
        EXECUTE format(
            'SELECT CASE WHEN is_called THEN last_value + 1 ELSE last_value END FROM %s',
            pg_get_serial_sequence(quote_ident(table_name), column_name)
        ) INTO next_id;
        RETURN NEXT;
    END LOOP;
END;
$$;

CREATE OR REPLACE FUNCTION reset_identity_sequences()
RETURNS VOID
LANGUAGE plpgsql
AS $$
BEGIN
    PERFORM setval(
        pg_get_serial_sequence(quote_ident(s.table_name), s.column_name), s.max_id + 1, FALSE
    )
    FROM identity_sequence_states() s;
END;
$$;

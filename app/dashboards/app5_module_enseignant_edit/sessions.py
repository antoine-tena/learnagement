"""Callbacks des sessions."""
from dash import Input, State, Output

import app5_module_tools

from .tables import update_table_session


def register_sessions(app):

    #
    # Session
    #

    # Mise à jour du filtre des promo en fonction du module selectionné
    @app.callback(
        Output('filtre_promo', 'options'),
        State('user_id', 'data'),
        Input('filtre_module', 'value'),
        State('token', 'data'),
        prevent_initial_call=True,
    )
    def update_filter_session_option(user_id, selected_module, token):
        df = app5_module_tools.get_moduleSessionByEnseignantId(token, user_id)

        options = []
        if not df.empty:
            options = [{'label': row['promo'], 'value': row['id_promo']} for _, row in df[df['id_module'] == selected_module][['id_promo', 'promo']].drop_duplicates().iterrows()]
        return options

    # Update session table
    @app.callback(
        Output('session_div', 'children', allow_duplicate=True),
        State('user_id', 'data'),
        Input('filtre_module', 'value'),
        Input('filtre_type', 'value'),
        Input('filtre_promo', 'value'),
        State('token', 'data'),
        prevent_initial_call=True,
    )
    def cb_update_table_session(user_id, selected_module, selected_type, selected_promo, token):
        return update_table_session(token, user_id, selected_module, selected_type, selected_promo)

    # Update teacher session
    @app.callback(
        Output('session_div', 'children', allow_duplicate=True),
        Input('table_session', 'data_previous'),
        State('table_session', 'data'),
        State('user_id', 'data'),
        State('filtre_module', 'value'),
        Input('filtre_type', 'value'),
        Input('filtre_promo', 'value'),
        State('token', 'data'),
        prevent_initial_call=True,
    )
    def cb_change_intervenant_session(previous, current, user_id, selected_module, selected_type, selected_promo, token):
        if previous is None:
            return update_table_session(token, user_id, selected_module, selected_type, selected_promo)
        else:
            row_changed = [row for row in current if row not in previous]
            if len(row_changed) > 0:  # else callback invoked by data deleted

                row_changed = row_changed[0]
                new_intervenant_id = int(row_changed['nouvel_intervenant'])
                id_session = int(row_changed['id_session'])

                if new_intervenant_id is None or new_intervenant_id == "":
                    ret = app5_module_tools.reset_intervenant_session(token, selected_module, id_session)
                else:
                    ret = app5_module_tools.set_intervenant_session(token, selected_module, id_session, new_intervenant_id)
                return update_table_session(token, user_id, selected_module, selected_type, selected_promo)

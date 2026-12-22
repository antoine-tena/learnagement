# learnagement#T-213 · Dash sert lui-même ses bibliothèques et images
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-22
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/dashboards/main.py`, `app/dashboards/main_app/sidebar.py`, `app/dashboards/assets/`, `docs/legal/`, `app/web/locales/` ; migration non ; contrat d'API non
- **Origin**: learnagement#T-186 et learnagement#T-185, 2026-12-22

Chaque écran des tableaux de bord envoie l'adresse IP de la personne à trois services extérieurs, et
perd sa mise en forme si l'un d'eux ne répond pas. Le web en PHP sert déjà les siennes
(learnagement#T-107).

Relu le 2026-12-22 :

- Bootstrap vient de `cdn.jsdelivr.net` (`dbc.themes.BOOTSTRAP`, `main.py`) ;
- Font Awesome vient de `use.fontawesome.com` (`dbc.icons.FONT_AWESOME`, `main.py`) ;
- le logo de la barre latérale est une image d'attente de `placehold.co` (`LOGO`, `sidebar.py`).

Hors de ce ticket : les tuiles d'OpenStreetMap, nécessaires aux cartes.

- [ ] Bootstrap et Font Awesome aux mêmes versions que `dash-bootstrap-components`, figées par un
      fichier de verrouillage, polices et licences comprises, servies par Dash
- [ ] Un vrai logo du dépôt à la place de l'image d'attente
- [ ] `polytech_rag/app/main.py` demande aussi Bootstrap au CDN ; et l'`@import` de Google Fonts dans
      `apc_dash/assets/styles/base_layout.css` n'est pas servi aujourd'hui (Dash ne lit que
      `app/dashboards/assets/`) : le retirer pour qu'il ne revienne pas
- [ ] Retirer les trois services de « Vos données » (`third_dash`, français et anglais) et de
      `docs/legal/README.md`

## Files

- `app/dashboards/main.py`, `app/dashboards/main_app/sidebar.py` — edit
- `app/web/container/web-libraries.json` — l'exemple à suivre

## Done when

Un test refuse toute feuille, script ou image d'un autre hôte dans la page servie par Dash, et un
navigateur coupé d'Internet affiche un tableau de bord avec son style et ses icônes.

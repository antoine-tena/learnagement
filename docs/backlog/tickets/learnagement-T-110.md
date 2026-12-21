# learnagement#T-110 · L'emploi du temps d'ADE arrive dans la base
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: in progress — branch feat/t110-t198-ade-import, since 2026-12-22
- **Opened**: 2026-12-21
- **Effort**: L · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `app/importers/`, `app/api/domains/` (route d'import), `database/migrations/` ; migration oui ; contrat d'API oui
- **Origin**: learnagement#T-86 croisé avec la table `EXT_seance_planned`

Chaque nuit, l'import garde un instantané JSON des agendas d'ADE. La table prévue pour ces séances,
`EXT_seance_planned`, n'est lue ni écrite par aucun code : la comparaison entre prévu et réel ne
peut donc pas s'afficher.

## Pistes, à choisir ou à remplacer

- [ ] Reconnaître module, type de séance, groupe et enseignant depuis le texte d'ADE ; que faire de
      ce qui n'est pas reconnu ?
- [ ] Passer par une route d'import de l'API, jamais par la base
- [ ] Garder la trace des séances déplacées ou annulées : c'est l'information la plus utile

## Files

- `app/importers/src/learnagement_scraping/ical_sync.py` — edit
- `app/api/domains/import_scraping.py` — source of truth de la façon d'importer

## Done when

Un instantané du jeu fictif donne les séances attendues en base ; un second passage n'ajoute rien ;
la part non reconnue est comptée et consultable.

# learnagement#T-156 · Des erreurs et des pages vides qui aident
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `app/web/`, `app/dashboards/` ; migration non ; contrat d'API non
- **Origin**: idée, 2026-12-21

Session expirée, API en panne, liste vide : la personne voit une page blanche, un message technique
ou un tableau sans ligne, sans savoir si c'est normal.

## Pistes, à choisir ou à remplacer

- [ ] Quatre cas à distinguer : rien à afficher, pas le droit, session finie, panne
- [ ] Pour une panne, un numéro à transmettre (learnagement#T-164)
- [ ] La session expirée ramène à la page demandée après connexion : le code le signale en « ToDo »

## Files

- `app/web/index.php` — edit
- `app/web/views/base/404.php` — source of truth du style
- `app/dashboards/app_tools.py` — edit

## Done when

API arrêtée, chaque page affiche le message de panne et aucune trace technique.

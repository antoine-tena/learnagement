# learnagement#T-130 · Un centre de notifications
- **Type**: idea
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: L · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `app/api/`, `app/web/`, `database/migrations/`, `deploy/env.*` ; migration oui ; contrat d'API oui
- **Origin**: relecture du code, 2026-12-21 : l'application n'envoie aucun message

Rendu ajouté, affectation publiée, séance déplacée, compte à activer : personne n'est prévenu. Tout
dépend d'une visite au bon moment.

## Pistes, à choisir ou à remplacer

- [ ] D'abord dans l'application, puis par mail, chacun choisissant
- [ ] Un résumé quotidien plutôt qu'un mail par événement
- [ ] L'envoi hors de la requête : quelle file de tâches, alors que Flavien veut attendre ?
- [ ] Jamais de mail réel hors production

## Files

- `app/web/components/navbar.php` — edit
- `app/api/core/` — edit, l'envoi

## Done when

Un événement choisi (affectation publiée) prévient la bonne personne une seule fois, dans
l'application et dans une boîte de test.

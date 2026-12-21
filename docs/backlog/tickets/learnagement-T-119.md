# learnagement#T-119 · S'accorder avec l'équipe du service IA avant février
- **Type**: task
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `app/assistant/`, `docs/assistant.md` ; migration non ; contrat d'API non
- **Origin**: mails du 2026-12-09 et du 2026-12-11 ; branche `feature/ai-service` (Mohamed Omar Hajri)

Flavien attend la proposition d'un groupe d'IDU 5 en février ou mars. Le fork a déjà repris et
déplacé leur service (learnagement#T-64) : sans échange, deux versions vont diverger.

## Pistes, à choisir ou à remplacer

- [ ] Confirmer avec Flavien qui pilote le groupe
- [ ] Proposer le contrat entre l'application et le service : routes, droits, format des réponses,
      coût par question
- [ ] Leur demander s'ils ont besoin d'une file de tâches : Flavien attend leur réponse pour en
      décider

## Files

- `app/assistant/service/` — source of truth de ce qui est repris
- `docs/assistant.md` — edit

## Done when

Un contrat d'une page accepté par les deux côtés, et le lieu unique où le code vivra.

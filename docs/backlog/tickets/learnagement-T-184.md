# learnagement#T-184 · Un contrôle de sécurité automatique de l'instance
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `tests/e2e/`, `.github/workflows/` ; migration non ; contrat d'API non
- **Origin**: idée, 2026-12-21, à partir de learnagement#T-56

Le `.env` lisible sur le web a été trouvé à la main. Une série de vérifications sur une instance
jetable l'aurait signalé le premier jour.

## Pistes, à choisir ou à remplacer

- [ ] Fichiers cachés, en-têtes, cookies, pages accessibles sans connexion, ports ouverts
- [ ] Un outil connu comme ZAP en passage léger, ou nos propres tests ciblés ?
- [ ] Seulement contre l'instance que la CI vient de créer

## Files

- `launcher/e2e.py` — edit
- `docs/security/general.md` — source of truth de ce qui est promis

## Done when

Rendre `/.env` lisible exprès fait échouer le contrôle, et chaque promesse de la doc a sa
vérification.

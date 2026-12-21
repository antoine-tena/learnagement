# learnagement#T-195 · La commande `gui` marche ou disparaît
- **Type**: bug
- **Priority**: ⚪ background
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: XS · **Owner**: — · **Due**: —
- **Session**: claude sonnet low
- **Touches**: `launcher/cli.py`, `README.md` ; migration non ; contrat d'API non
- **Origin**: relecture du code, 2026-12-21

`python Learnagement.py gui` répond que son outil n'est pas publié sur PyPI : personne ne peut s'en
servir.

## Pistes, à choisir ou à remplacer

- [ ] La retirer, ou demander à Flavien s'il compte publier cet outil ?
- [ ] Une interface en texte dans le terminal servirait-elle mieux les débutants ?

## Files

- `launcher/cli.py` — edit

## Done when

La commande ouvre quelque chose sur une installation neuve, ou n'existe plus et le README le dit.

# learnagement#T-167 · Trouver les requêtes lentes avant les utilisateurs
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `database/migrations/`, `app/api/domains/`, `launcher/perf.py` ; migration oui (index) ; contrat d'API non
- **Origin**: idée, 2026-12-21

Le développement se fait sur un petit jeu : une requête lente n'apparaît qu'en production. Les vues
`ExplicitSecondaryKs_*` sont jointes presque partout, et leur coût n'est pas connu.

## Pistes, à choisir ou à remplacer

- [ ] Jouer toutes les routes de lecture sur le jeu `large`, garder les vingt plus lentes et leur
      plan
- [ ] Un index par preuve, jamais par principe
- [ ] Refaire la mesure sur Postgres (learnagement#T-39) avant d'y passer

## Files

- `launcher/perf.py` — edit
- `launcher/fake_data/generator.py` — source of truth des volumes

## Done when

Le tableau avant et après est dans la PR ; aucune route de lecture ne dépasse une seconde sur le jeu
`large`, ou le ticket dit pourquoi.

# learnagement#T-175 · Prouver que l'affectation de mobilité est juste
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: in progress — branch fix/mobility-quota-grades-rank, since 2026-12-22
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `app/api/tests/`, `app/api/domains/lnm_mobility_assignment/` ; migration non ; contrat d'API non
- **Origin**: idée, 2026-12-21, à partir de `algorithm.py`

Les tests couvrent des cas choisis. L'algorithme mérite des garanties vraies sur des milliers de
campagnes tirées au hasard.

## Pistes, à choisir ou à remplacer

- [ ] Jamais plus d'affectés que de places, ni que de quotas ; un seul vœu par étudiant et par
      semestre
- [ ] Personne n'est refusé d'une place restée libre pour lui
- [ ] À égalité de note, la date d'envoi départage : est-ce voulu par les relations internationales
      ?
- [ ] Le nom « round-robin » est-il le bon ? Le code sert les étudiants un par un, par note

## Files

- `app/api/domains/lnm_mobility_assignment/algorithm.py` — source of truth
- `app/api/tests/test_mobility_algorithm.py` — test

## Done when

Les garanties tiennent sur mille campagnes générées, et une faute introduite exprès est attrapée.

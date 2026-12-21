# learnagement#T-209 · Relancer l'affectation respecte les réponses données
- **Type**: bug
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-22
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `app/api/domains/lnm_mobility_assignment/` ; migration non ; contrat d'API non
- **Origin**: garanties fausses trouvées par learnagement#T-175

Relancer l'affectation ignore les places déjà acceptées (deux affectés pour une place) et remettrait
les réponses à « en attente ». À note et date égales, l'ordre des lignes en base départage, donc le
hasard du stockage.

Décidé le 2026-12-22, à la place des relations internationales :
- Une réponse donnée ne change plus. Une place acceptée est décomptée des places et des quotas avant
  le calcul ; un étudiant qui a refusé garde son refus et n'est pas réaffecté. Seules les
  affectations en attente sont recalculées.
- Second départage : un tirage reproductible, calculé depuis l'année scolaire et le numéro de
  l'étudiant. Même entrée, même résultat, sans favoriser les petits numéros.

- [ ] Reproduire la remise à « en attente », vue seulement dans le code
- [ ] Les deux `xfail` de `test_mobility_assignment_counterexamples.py` passent
- [ ] Une place acceptée sur une capacité de 1 : une relance n'affecte personne d'autre
- [ ] Écrire les deux règles dans `docs/mobility/`, corriger « 6 vœux » en 5 et la docstring de
      `save_assignments`

## Files
- `app/api/domains/lnm_mobility_assignment/algorithm.py` : edit
- `app/api/domains/lnm_mobility_assignment/queries.py` : edit

## Done when
Les garanties de T-175 tiennent aussi pour une relance, et l'ordre des lignes en base ne change rien.

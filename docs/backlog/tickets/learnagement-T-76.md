# learnagement#T-76 · Stages : modifier et supprimer limités à sa filière, sur le dev de Flavien
- **Type**: bug
- **Priority**: 🔴 critical
- **Status**: to verify — [PR 18](https://github.com/FlavienVernier/learnagement/pull/18) ouverte le 2026-12-10 (`fix/stages-update-delete`), à merger par Flavien
- **Opened**: 2026-12-10
- **Effort**: S · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet high
- **Touches**: dépôt de Flavien, `origin/dev` : `backend_python/access_control/`, routes des stages, leurs tests ; rien dans le fork ; migration non ; contrat d'API non
- **Origin**: réponse de Flavien du 2026-12-09 (point 9 : « déjà corrigé ») ; vérifié le 2026-12-09 sur `origin/dev`

Sur `origin/dev`, un responsable de stages d'une autre filière ne peut plus **créer** de stage,
mais peut encore en **modifier** et en **supprimer** : seule la création passe par
`internship_responsibility_covers` (`backend_python/access_control/predicates.py`) ; `DELETE` et
`PATCH` de `backend_python/user/LNM_internship.py` acceptent toute responsabilité « stage »
(`"filiere": "any", "annee": "any"`) et ne vérifient même pas que le stage est à l'étudiant de
l'URL (leur `ToDo`). Le fork est déjà correct
(`app/api/tests/test_stage_responsibility.py` : `test_delete_stage_according_to_responsibility`,
`test_patch_stage_teacher_according_to_responsibility`,
`test_the_student_in_the_url_does_not_widen_the_scope`).

Ce correctif vise la production de Flavien, qui sert de vrais étudiants : il ne peut pas attendre
le merge du fork. C'est l'exception à « tout en une fois », réservée à une faille en production.

- [ ] Reproduire d'abord sur `origin/dev` : test qui fait supprimer, par un responsable IDU, le
      stage d'un étudiant d'une autre filière, et attend 403 (il échoue aujourd'hui)
- [ ] Branche `bugfix/stage-scope-edit-delete` depuis `origin/dev` (noms de Flavien,
      `docs/git.md`) ; `PATCH` et `DELETE` vérifient la filière et l'année du **stage en base**,
      pas celles de l'URL, comme dans le fork
- [ ] Les tests du fork portés, mêmes valeurs attendues ; ceux de Flavien toujours verts
- [ ] Pousser la branche sur le fork ; la PR vers `FlavienVernier/learnagement` `dev` seulement
      après l'accord de l'utilisateur (texte de la PR proposé dans le bilan)

## Tests attendus
| Cas | Attendu |
|---|---|
| Responsable IDU 4, `DELETE` d'un stage d'un étudiant MM 4 | 403, stage toujours là |
| Responsable IDU 4, `PATCH` du même stage | 403, stage inchangé |
| Responsable IDU 4, `DELETE` d'un stage IDU 4 | 200 |
| Responsable IDU, URL `/etudiants/<un IDU>/stages/<stage MM>` | 403 |
| Responsable des études | 200 sur tous |

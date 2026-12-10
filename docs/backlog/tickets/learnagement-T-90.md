# learnagement#T-90 · Intégrer les branches d'agy, une migration à la fois
- **Type**: task
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-11
- **Effort**: M · **Owner**: @antoine-tena · **Due**: — · **Session**: claude opus low
- **Touches**: `antoine-tena` ; migration oui (renumérotation)
- **Origin**: une vingtaine de tickets faits en parallèle par `agy` depuis le 2026-12-10

État relevé le 2026-12-11 :

- **Ne pas merger** : `feat/t74-alembic-migrations` (Alembic écarté) ni
  `feat/t71-unique-account-table` (forme dépassée).
- **Cinq branches ajoutent une `V0.4.4`** : `feat/t65-…` (`project_passes`), `fix/t68-…` et
  `feat/t83-…` (`revoked_tokens`, à comparer : un seul fichier doit rester), `feat/t73-…`
  (`student_retention`), `feat/t71-…` (écartée).

- [ ] Merger une branche à la fois ; renuméroter chaque migration à la suivante libre au moment
      de son merge, avant le merge ; les autres reprennent `antoine-tena` ensuite
- [ ] `done.md` : garder toutes les lignes ; fichiers générés (`openapi.json`, `api.d.ts`) :
      refaits par `ion repo contract`, jamais résolus à la main
- [ ] `feat/t73-…` : ne pas dépendre de la table des comptes de learnagement#T-71
- [ ] Après le dernier merge : les migrations appliquées dans l'ordre sur une MySQL 8.4 jetable

## Tests attendus
| Cas | Attendu |
|---|---|
| Versions dans `database/migrations/` | toutes différentes |
| Base neuve du jeu fictif | s'initialise sans erreur |
| `ion repo check --all --tests` | vert |

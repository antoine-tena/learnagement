# learnagement#T-74 · Alembic pour les migrations, sur le SQLAlchemy de Flavien
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-10
- **Effort**: M · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet high
- **Touches**: `app/api/models/`, `app/api/db/`, `database/migrations/`, `launcher/db.py`, `docs/db/` ; migration oui (outil) ; contrat d'API non
- **Origin**: réponse de Flavien du 2026-12-09 (point 3.6 : SQLAlchemy « en cours », rien sur Alembic) ; learnagement#T-39

Flavien passe l'API à SQLAlchemy sur `origin/refactor/sqlalchemy_migration` (ses commits des 8 et
9 décembre). Les migrations restent des fichiers `VX.Y.Z__*.sql` appliqués par le lanceur.
Décidé (plein pouvoir) : **Alembic**, dès maintenant sur MySQL, pour que le passage à PostgreSQL
(learnagement#T-39) soit lui-même une suite de migrations relues.

- [ ] Reprendre `origin/refactor/sqlalchemy_migration` dans le fork (règles du report de
      learnagement#T-64 : comportement, pas texte ; `Repris de <sha> (Flavien Vernier).`)
- [ ] Alembic dans `app/api/` (`uv add alembic`, justifié dans le commit) ; `env.py` lit les
      modèles SQLAlchemy et l'URL du `.env`
- [ ] Révision de départ = le schéma actuel (`V0.99.0` compris) ; une base existante est marquée
      à cette révision (`alembic stamp`) par le lanceur, sans rien rejouer
- [ ] `launcher/db.py` : l'initialisation et `start` appliquent `alembic upgrade head` ; les
      fichiers `VX.Y.Z__*.sql` restent pour l'histoire, plus appliqués
- [ ] CI : `alembic check` (modèles et migrations d'accord) ; une migration de schéma ne contient
      pas de logique métier ([COMMITS])
- [ ] `docs/db/README.md` : écrire une migration ; README (« Changements d'interface »)
- [ ] Essai sur une MySQL 8.4 jetable : base neuve et base existante du jeu fictif, mêmes
      tables, vues, triggers et procédures avant et après (`structuredb` comparé)

## Tests attendus
| Cas | Attendu |
|---|---|
| Base neuve, `upgrade head` | même structure que l'initialisation SQL d'aujourd'hui |
| Base existante, premier `start` | marquée à la révision de départ, aucune donnée touchée |
| Modèle changé sans migration | `alembic check` échoue en CI |
| `downgrade -1` puis `upgrade head` | structure identique |

Première des trois migrations : avant learnagement#T-71 et learnagement#T-73. Une fois mergé,
cocher la case Alembic de learnagement#T-39.

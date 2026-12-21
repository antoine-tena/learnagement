# learnagement#T-84 · Les droits décrits à un seul endroit, testés et extractibles
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: en attente de Flavien — socle vérifié sur `develop` (`b9bd83fa`) : `app/api/access_control/` découpé (10 modules, max 218 lignes ≤ 300), 145/145 routes d'`openapi.json` déclarées et couvertes (725 cas matrice), export JSON et `openapi.json --check` verts, `ruff`/`mypy`/`lint-imports` verts, `pytest` complet 1 229/1 229 (85,28 %). Ancienne branche `feat/t84-centralized-access-control` obsolète (à ne pas reprendre). Reste à figer le format d'export attendu par Flavien pour son lignage
- **Opened**: 2026-12-10
- **Effort**: L · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet high
- **Touches**: `app/api/access_control/`, `app/api/domains/`, `app/api/system/access_auth/`, `app/api/tests/` ; migration non ; contrat d'API non
- **Origin**: réponse de Flavien du 2026-12-09 : « non » à la question b) (droits dans la base), son but est d'extraire la gestion des droits pour du lignage de données prédictif

La base ne vérifie rien : l'API est la seule protection, sur environ 135 opérations, avec du code
écrit en partie par des étudiants. Et Flavien veut pouvoir **lire** les droits hors du code.

- [x] Les routes qui les extraient répondent à nouveau (learnagement#T-77) ; elles ne voient que
      les requêtes déclarées en dictionnaire, pas celles écrites dans les routes
- [x] Un test qui parcourt toutes les routes d'`openapi.json` : chacune déclare qui peut l'appeler,
      une route sans déclaration fait échouer la CI
- [x] Une matrice route × profil (anonyme, étudiant, enseignant, responsabilités, administratifs)
      avec le code attendu, jouée contre une base du jeu fictif
- [x] Les règles en données (`access_control/rules.py` comme seule source), exportables en JSON
- [ ] Demander à Flavien le format que son lignage attend avant de figer l'export (il propose
      d'en discuter, avec `MRDBF_`)

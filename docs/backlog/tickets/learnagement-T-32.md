# learnagement#T-32 · Des tests pour le PHP et les tableaux de bord
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-10-30
- **Effort**: L · **Owner**: — · **Due**: — · **Session**: claude sonnet medium
- **Touches**: `app/web/tests/`, `app/dashboards/tests/` ; migration non ; contrat d'API non
- **Origin**: revue de l'arborescence ; mail à Flavien du 2026-12-11 (« le PHP et Dash restent peu testés »)

Mesuré le 2026-12-10 : le web a 9 700 lignes pour 300 lignes de tests, tous en JavaScript (75
fichiers PHP, aucun test) ; Dash 13 500 pour 800 ; l'API est couverte à 66 %.

- [x] `app/dashboards/` : les parcours critiques (menu, aiguillage des URL, client de l'API,
      jeton, calculs de dates), sans réseau
- [ ] PHP : un lanceur de tests, puis la session, le proxy de l'API, les contrôles d'accès
- [ ] Dash : les pages qui écrivent (modules, stages, étudiants, maquette)
- [ ] La couverture mesurée en CI, avec un plancher qui ne fait que monter

## Tests attendus
| Cas | Attendu |
|---|---|
| Page protégée du web sans session | redirection vers la connexion |
| `apiProxy.php` sans jeton | refus, aucune requête à l'API |
| Écriture Dash refusée par l'API (403) | message d'erreur, rien d'affiché comme enregistré |

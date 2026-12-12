# learnagement#T-95 · Chez Flavien : plus aucun jeton dans les liens
- **Type**: bug
- **Priority**: 🟠 important
- **Status**: in review — PR https://github.com/FlavienVernier/learnagement/pull/22 ouverte le 2026-12-12, branche bugfix/token-in-links-pr (9b9b7e8c), 11 tests verts ; reste : sa relecture et sa fusion
- **Opened**: 2026-12-12
- **Effort**: S · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet medium, bugfix/token-in-links-pr
- **Touches**: dépôt de Flavien, `dev` : `front_PHP/views/dashboard/python.php`, `nextjs.php`, `utils/auth.php`, `front_DashPlotly/main.py` ; fork : vérification après learnagement#T-93 ; migration non ; contrat d'API non
- **Origin**: mail de Flavien du 2026-12-11 (« dès que les tests recettes passent, le point à régler est le token dans les liens ») ; fait dans le fork par learnagement#T-34

Un jeton dans une URL fuit : historique du navigateur, journaux d'Apache et de Traefik, en-tête
`Referer`. Sur `dev`, le PHP ouvre Dash et Next avec `?jwt_token=` (`python.php:15`,
`nextjs.php:16`) et la barre latérale de Dash recopie l'argument dans chaque lien
(`main.py:158`). Le fork l'a réglé (learnagement#T-34) : cookie `lnm_token` `HttpOnly`,
`SameSite=Strict`, `Secure` en HTTPS. C'est le premier sujet que Flavien veut traiter : la PR doit
être prête quand il s'y met, pour qu'il ne le refasse pas.

- [x] Fork, après learnagement#T-93 : `grep -rnE "[?&](jwt_)?token=" app lab` hors tests ne
      trouve rien (la reprise de `dev` n'a rien ramené)
- [x] Branche depuis `upstream/dev` à jour, suffixe `-pr`, à ses noms (`bugfix/`, `docs/git.md`) :
      le changement de learnagement#T-34 porté sur ses chemins, rien d'autre
- [x] Le cookie ne passe pas d'un sous-domaine à l'autre : Dash servi sur un chemin du web
      (`<domaine>/dash`, point 11 du mail du 2026-12-08) ou cookie limité aux seuls hôtes de
      l'application, jamais aux projets des étudiants ; le choix écrit dans la notice
- [x] Notice : ce qui change, comment vérifier, retour arrière ; texte soumis à l'utilisateur
      avant ouverture (learnagement#T-89)

## Tests attendus
| Cas | Attendu |
|---|---|
| Ouverture de Dash depuis le PHP, connecté | page servie, aucun jeton dans l'URL ni dans les liens de la barre |
| Requête Dash avec `?jwt_token=abc` | jeton ignoré ; le journal ne contient pas `abc` |
| Cookie absent ou expiré | renvoi vers la connexion, pas d'erreur 500 |
| Projet étudiant sur `*.<domaine>` | ne reçoit pas le cookie |

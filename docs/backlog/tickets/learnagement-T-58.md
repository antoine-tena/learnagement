# learnagement#T-58 · Reprendre dev : l'API
- **Type**: task
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-08
- **Effort**: L · **Owner**: @antoine-tena · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `app/api/` sauf `Containerfile`, `container/`, `compose.yaml` ; migration non ; contrat d'API oui ; front non
- **Origin**: `origin/dev` 44441b77

Contrat partagé par learnagement#T-58, learnagement#T-59 et learnagement#T-60 (les noms de Flavien
remplacent ceux du fork, posés le 2026-12-08 et jamais publiés en production) : variable
`INTERNAL_PROXY_SECRET` (au lieu de `PROXY_SHARED_SECRET`), en-têtes `X-Client-IP` et
`X-Internal-Token` (au lieu de `X-Forwarded-For` et `X-Proxy-Token`) du PHP vers l'API,
`TRUSTED_PROXY_IPS` lue par le PHP pour croire Traefik.

- [ ] Limite des échecs de connexion (`auth/login_throttle.py`, `get_client_ip`) ; la limite de débit
      du fork (`core/rate_limit.py`) reste et lit la même adresse
- [ ] Stages : `LNM_internship.py`, les prédicats de responsabilité, le filtre des étudiants
- [ ] Ajout d'étudiants par l'administratif : `LNM_admin.py`, ses requêtes
- [ ] Graphe modules-compétences : `LNM_graph.py`, ses requêtes
- [ ] Vérification des maquettes : `MAQUETTE_module.py`
- [ ] Le reste : `app.py`, `api/`, `core/`, `init.py`, `system/`, `LNM_filiere_requests.py`
- [ ] Les tests de Flavien portés, mêmes valeurs attendues : `test_admin_import.py`,
      `test_maquette_filiere.py`, `test_stage_responsibility.py`
- [ ] Données personnelles : un test vérifie qu'un échec de connexion et un ajout d'étudiants
      n'écrivent ni login, ni mail, ni nom dans les logs ; les paramètres SQL n'y vont pas non plus
- [ ] Un ajout d'étudiants respecte l'unicité des personnes (`V0.4.3`) : un mail déjà pris par un
      enseignant donne une erreur claire, pas une 500 (test)
- [ ] `app/api/openapi.json` réécrit par sa commande, aucune route existante cassée

## Règles communes du report
- Source figée : `origin/dev` au commit `44441b77`, base commune `0b17a19b`. Lire le changement par
  `git diff 0b17a19b 44441b77 -- <ancien chemin>` et `git log 0b17a19b..44441b77 -- <ancien chemin>` ;
  correspondance des chemins : `docs/moved.md` (`backend_python/` → `app/api/`, `front_PHP/` →
  `app/web/`, `front_DashPlotly/` → `app/dashboards/`, `docker/`, `docker_compose.py`, `env.py`,
  `config.py`, `Learnagement.py` → `launcher/` et `deploy/`).
- Reporter le comportement, pas le texte : dans les fichiers découpés du fork, avec ses règles.
  Deux corrections du même défaut : garder la plus sûre, sans perdre un cas couvert par l'autre.
- Une route, un champ JSON, une clé d'URL ou une variable d'environnement de Flavien garde son nom.
- Chaque commit cite sa source dans son corps : `Repris de <sha> (<auteur>).`
- Ne pas toucher au `README.md` ni au `CLAUDE.md` de la racine : écrire les lignes à y ajouter dans
  la section « Pour le README » de ce ticket, l'orchestrateur les y met.
- Finir par la section « Bilan » de ce ticket : chaque commit source concerné, reporté, déjà
  présent (où) ou écarté (pourquoi). Rien n'est écarté en silence.

## Pour le README

## Bilan

# learnagement#T-58 · Reprendre dev : l'API
- **Type**: task
- **Priority**: 🟠 important
- **Status**: in progress — branch feat/t58-dev-api, since 2026-12-08, rapport de l'agent à relire (voir le Bilan)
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

- [x] Limite des échecs de connexion (`auth/login_throttle.py`, `get_client_ip`) ; la limite de débit
      du fork (`core/rate_limit.py`) reste et lit la même adresse
- [x] Stages : `LNM_internship.py`, les prédicats de responsabilité, le filtre des étudiants
- [x] Ajout d'étudiants par l'administratif : `LNM_admin.py`, ses requêtes
- [x] Graphe modules-compétences : `LNM_graph.py`, ses requêtes
- [x] Vérification des maquettes : `MAQUETTE_module.py`
- [x] Le reste : `app.py`, `api/`, `core/`, `init.py`, `system/`, `LNM_filiere_requests.py`
- [x] Les tests de Flavien portés, mêmes valeurs attendues : `test_admin_import.py`,
      `test_maquette_filiere.py`, `test_stage_responsibility.py`
- [x] Données personnelles : un test vérifie qu'un échec de connexion et un ajout d'étudiants
      n'écrivent ni login, ni mail, ni nom dans les logs ; les paramètres SQL n'y vont pas non plus
- [x] Un ajout d'étudiants respecte l'unicité des personnes (`V0.4.3`) : un mail déjà pris par un
      enseignant donne une erreur claire, pas une 500 (test)
- [x] `app/api/openapi.json` réécrit par sa commande, aucune route existante cassée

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

- Variable `INTERNAL_PROXY_SECRET` : le secret que le front PHP présente à l'API (`X-Internal-Token`)
  avec l'adresse du client (`X-Client-IP`). L'API ne croit cette adresse qu'avec le secret et si c'est
  une adresse IP valide ; sinon elle compte celle de la connexion. Elle sert à la limite de débit
  (`60/minute` sur `/token`) et à la limite des échecs de connexion.
- Limite des échecs de connexion : 5 échecs gratuits par compte et adresse, 30 par adresse, puis un
  verrouillage de 30 s doublé à chaque échec jusqu'à 15 min (réponse 429, `Retry-After`) ; un compte
  attaqué de toutes les adresses est signalé dans le journal, jamais bloqué. En mémoire : une seule
  instance de l'API.
- Routes ajoutées : `GET /etudiants/stage_assignable`, `POST /admin/etudiants/` et
  `POST /admin/etudiants/import` (rôle « Administrator Administrator », 409 si la base refuse un
  mail déjà pris par un enseignant ou un administratif), `GET /filieres/{nom_filiere}/maquette`,
  `GET /filieres/dags/graph`. `GET /filieres/dags` rend aussi `libelle_composante_essentielle`.
- Routes dont la règle change : créer (`POST /etudiants/{id}/stage`), modifier (`PATCH`) ou retirer
  (`DELETE`) un stage demande le rôle `responsable_etudes` ou une responsabilité « stage » qui couvre
  la filière et l'année de l'étudiant du stage ; le rôle `responsable_stages` seul n'y suffit plus.
- L'API n'a plus de CORS (aucun navigateur ne l'appelle) ; ses journaux ne portent plus ni les
  paramètres SQL ni la liste des rôles (elle contient le nom de la personne).

## Bilan

Chaque commit source de `backend_python/` entre `0b17a19b` et `44441b77`, dans l'ordre :

- `73eee318` graphe modules-compétences : reporté (`domains/curriculum_graph/`, `LNM_filiere_requests`).
- `315d5753` refonte du graphe : reporté (requêtes dans `curriculum_graph/queries.py`).
- `e878a4ee` Traefik : journal SQL sur une ligne (`compact_sql`) reporté, mais sans les paramètres ni
  les rôles ; `proxy_headers` d'uvicorn écarté (voir plus bas) ; `requirements.txt` écarté (le fork
  gère ses dépendances par `pyproject.toml` et `uv.lock`).
- `cf94d49a` `print` en journal, code commenté : déjà présent (structlog dans `core/logging.py`,
  `init/`, `system/access_auth/`, `domains/maquette_module/`).
- `fe294e89` journal de `route_factory`, `HealthFilter` : déjà présents (`core/logging.py`) ; CORS
  commenté : reporté en le retirant (`app.py`).
- `f08af6d1` limite des échecs de connexion : reporté (`auth/login_throttle.py`,
  `auth/authenticate_lnm.py`) ; `forwarded_allow_ips` d'uvicorn écarté (voir plus bas).
- `7befe103`, `86f38f58` `requirements*.txt` seulement : écartés (uv). Le « local domain » de
  `86f38f58` est hors de l'API (learnagement#T-59).
- `0bc20d7d` refonte de la limite, clé de compte sans casse, `get_client_ip` : reporté
  (`core/client_address.py` avec les noms `INTERNAL_PROXY_SECRET`, `X-Client-IP`, `X-Internal-Token`).
- `6b6e9d6b` ajout d'étudiants : reporté (`domains/student_import/`, tests de `test_admin_import.py`).
- `ba59056b` responsabilités des stages : reporté (`domains/lnm_etudiant/student_internship_assignment.py`,
  `access_control/predicates.py`, `test_stage_responsibility.py`).
- `e7685cce` responsabilités corrigées, tests de l'ajout d'étudiants : reporté (prédicats, tests).
- `40b43dca` filtre des étudiants affectables : reporté (`GET /etudiants/stage_assignable`).
- `44441b77` vérification des maquettes : reporté (`domains/maquette_module/program_curriculum.py`,
  `is_current_user_filiere_responsible`, `test_maquette_filiere.py`).

Choix de sécurité où le fork et Flavien divergent (le plus sûr est gardé) :

- Le journal SQL de Flavien écrit `params=` et `roles` : écarté. Les paramètres portent noms et mails,
  les rôles le nom complet de la personne (`ExplicitSecondaryK`). Le journal garde le texte de la
  requête sur une ligne, `user_id` et `main_role` ; le moteur SQL cache aussi les paramètres des
  erreurs (`hide_parameters`). Les journaux de connexion écrivent `main_role` et non `roles`.
- L'alerte « compte attaqué de partout » de Flavien nommait le compte dans le journal : elle ne
  donne plus que le nombre d'échecs.
- uvicorn garde `proxy_headers=False` : Flavien le passait à `True` pour un sous-réseau entier
  (`172.18.0.0/16`), ce qui ferait croire `X-Forwarded-For` sans secret.
- `X-Client-IP` doit être une adresse IP valide (Flavien aussi) ; le secret se compare en octets.
- Changer le tuteur d'un stage (`PATCH`) ou le retirer (`DELETE`) : Flavien accepte toute
  responsabilité « stage », quel que soit son périmètre ; ici le périmètre est celui de l'étudiant du
  stage en base, comme pour la création. Un responsable des stages IDU ne retire plus un stage SEA.
- Un mail déjà pris par un enseignant ou un administratif (V0.4.3) : erreur claire du rapport
  d'ajout, et 409 si la base le refuse malgré tout (Flavien : 500).

Autres écarts : le test `existant_par_login_ignore_avec_skip_existing` que Flavien avait mis en
commentaire est réécrit sur le mail et actif ; les tests portés visent les modules du fork
(`domains.student_import.service`, `domains.lnm_etudiant.student_internship_assignment`,
`domains.maquette_module`), mêmes valeurs attendues ; `GET /filieres/dags` garde la jointure
interne de Flavien avec les composantes : une compétence sans composante n'y figure plus. Rien n'a
tourné contre une vraie MySQL : le 409 repose sur le `sqlstate` `45000` du pilote, simulé en test.

# learnagement#T-89 · Chez Flavien : les changements en petites PR avec notice
- **Type**: task
- **Priority**: 🟡 normal
- **Status**: blocked — waiting for learnagement#T-82
- **Opened**: 2026-12-11
- **Effort**: L · **Owner**: @antoine-tena · **Due**: — · **Session**: claude opus low
- **Touches**: dépôt de Flavien, `dev` ; selon chaque PR
- **Origin**: mail à Flavien du 2026-12-11 (30 à 60 PR, dont une vingtaine de corrections)

Ordre donné par Flavien le 2026-12-11 : le jeton dans les liens (learnagement#T-95), puis la
bibliothèque `.env` (learnagement#T-96), puis les numéros de personnes (learnagement#T-71) ;
les sauvegardes (learnagement#T-97) après. Il a validé la démarche (déplacement, puis petites PR)
mais relit peu avant les vacances.

Chaque PR tient un sujet, avec ses tests et une notice courte (ce qui change, pourquoi, comment
vérifier). Les corrections d'abord. Sa réponse fixe les priorités, les limites et le rythme ;
rien ne s'ouvre sans l'accord de l'utilisateur. Deux PR ouvertes au plus à la fois
(`docs/pull-request-flavien.md`).

- [x] La liste des lots du fork à envoyer, corrections en tête, ce que `dev` a déjà écarté
- [ ] Une première PR, relue par l'utilisateur, avant d'en préparer d'autres
- [ ] Puis au rythme choisi ; ce ticket se ferme quand la liste est vide ou abandonnée

## Préalable (avant le flot de petites PR)

- **learnagement#T-82** — PR de déplacement pur (`app/`, `lab/`, `database/`, `deploy/`, `launcher/`,
  `docs/`), préparée après la synchro `learnagement#T-93`, sans aucun changement de comportement.
  *Exception* : le lot 1 (`learnagement#T-95`) est déjà porté sur les chemins actuels de
  `upstream/dev` et peut partir dès que les tests de recette de Flavien passent.

## Liste ordonnée des lots à proposer

Règle de nommage chez Flavien : branches `bugfix/` ou `feature/` selon `docs/git.md`, suffixe `-pr`,
chaque PR limitée à un sujet avec tests et notice courte (ce qui change, pourquoi, comment vérifier,
retour arrière).

### 1. Corrections de bugs et sécurité (en tête)

1. **learnagement#T-95** *(ordre Flavien #1 — fork : T-34, T-67)* · Plus aucun jeton JWT dans les
   URL : cookie `lnm_token` (`HttpOnly`, `SameSite=Strict`, `Secure` en HTTPS), Dash sous
   `<domaine>/dash` ou cookie borné aux seuls hôtes de l'application (jamais aux projets étudiants).
   Branche PR déjà prête sur `upstream/dev`.
2. **learnagement#T-56 / T-57** *(suivi prod)* · Vérifier `/.env` en 403 en production et rotation
   des secrets (le retrait du `.env` des dossiers applicatifs est déjà dans `dev`).
3. **learnagement#T-68** · Déconnexion réelle : `jti` dans les JWT, révocation en base
   (`LNM_revoked_token`, `POST /logout`), appel par le front PHP avant suppression du cookie.
4. **learnagement#T-69 + T-43** · Durcissement web : refus de `CAS_MOCK_ENABLED=true` en `prod`,
   `PHPSESSID` `SameSite=Strict` + `HttpOnly`, en-têtes HTTP Apache (`HSTS` en HTTPS,
   `X-Content-Type-Options`, `Referrer-Policy`, `CSP-Report-Only`), retrait du code mort proxy CAS.
5. **learnagement#T-28 + T-18** · Sécurité Dash et front : vérification obligatoire de la signature
   JWT (`JWT_SIGNING_KEY`), retrait des données personnelles (mail, nom, jeton) des logs.
6. **learnagement#T-16** · Activation de compte par lien à usage unique (plus de hachage de mot de
   passe dans le navigateur).
7. **learnagement#T-54 + T-55** · Une seule carte de mobilité (suppression du doublon
   `mobility-map-open`) et correction du quota de places (400 → 200).
8. **learnagement#T-78** · Corrections des pages Dash en erreur sur le jeu de données fictives
   (après vérification finale).
9. **learnagement#T-36 + T-40 + T-14 + T-19** · Front Next.js (dans `lab/javascript/nextjs/`) :
   rebranchement des 7 routes proxy cassées, redémarrage du conteneur, mise à jour Next 16 (faille
   middleware corrigée), Zod 4 et audit des dépendances.
10. **learnagement#T-08 + T-15** · Python : retrait des `except:` nus et dates sans fuseau
    (`clock.py` heure de Paris) ; correction des intitulés de modules abîmés (`V0.4.1`).

### 2. Priorités explicites de Flavien (mail du 2026-12-11)

*(Rappel : `learnagement#T-95` est déjà le lot n° 1 ci-dessus.)*

11. **learnagement#T-96** *(ordre Flavien #2)* · Bibliothèque indépendante d'isolation des variables
    d'environnement par conteneur (`packages/env_manifest/`, manifeste `deploy/env.manifest.toml`,
    zéro dépendance hors bibliothèque standard Python, `docs/adr/0004`).
12. **learnagement#T-71 + T-25** *(ordre Flavien #3)* · Numéros de personnes uniques sur les trois
    tables attribués par l'API : renumérotation, retrait d'`AUTO_INCREMENT`, vue `account_id`,
    attribution en transaction verrouillée, contrôle administrateur (`docs/adr/0003`), complété par
    l'unicité login/mail entre tables (`V0.4.3`).
13. **learnagement#T-97 + T-44** *(ordre Flavien #4)* · Sauvegarde incrémentale chiffrée en sidecar
    (`restic`), destination paramétrable (`BACKUP_REPOSITORY` local / monté / `sftp:` / `rclone:`,
    FTP en clair refusé), instantanés étiquetés par version Flyway et restauration migrée
    (`restore-backup`).

### 3. Socle base de données, API et production

14. **learnagement#T-88** · Flyway applique les migrations au démarrage (renumérotation des doublons
    `V0.2.x`, migration répétable `R__trigger_init.sql`, baseline automatique sur base existante).
15. **learnagement#T-66** · L'API ne modifie plus le schéma au démarrage (création des vues déplacée
    dans le lanceur, compte MySQL dédié limité à `SELECT/INSERT/UPDATE/DELETE/EXECUTE`).
16. **learnagement#T-70** · Suivi de production et alertes par mail : GlitchTip auto-hébergé, SMTP
    USMB, 5xx, p95 > 2 s, sondes en échec ×2, heartbeat sauvegarde, sans données personnelles.
17. **learnagement#T-06 + T-45 + T-52** · Conteneurs durcis (Podman, non-root, digests épinglés,
    sondes), phpMyAdmin hors production (ou local uniquement), préparation charge (`API_WORKERS`,
    OpenTelemetry optionnel).
18. **learnagement#T-39** · Migration MySQL → PostgreSQL à l'identique (après Flyway et T-71).
19. **learnagement#T-63** · Socle Kubernetes (`deploy/kubernetes/`, Kustomize).

### 4. Outillage, tests, qualité et données fictives

20. **learnagement#T-05 + T-07 + T-94** · `uv` partout (`pyproject.toml` / `uv.lock`), lanceur
    modulaire (`launcher/`), versions alignées Python / Node / PostgreSQL.
21. **learnagement#T-51 + T-23** · Générateur de données fictives reproductibles (`fake-data`) et
    extraction de structure (`structuredb`).
22. **learnagement#T-32 + T-79 + T-46 + T-13** · Suites de tests PHP / Dash / E2E avec planchers de
    couverture, garde-fous automatisés (ruff, mypy, PHPStan, deptrac, ESLint) et logs structlog JSON
    en production.
23. **learnagement#T-17 + T-20 + T-35** · Mise en forme/lint API et Next (zéro `any`), retrait du
    SQL mort dans le PHP et ajout des routes API manquantes.

### 5. Fonctionnalités, conformité, IA, imports et lab

24. **learnagement#T-42** · Jeton de service lecture seule (`READONLY_SERVICE_TOKEN`) pour l'accès
    de projets extérieurs aux 16 routes `GET` maquettes/modules (`docs/adr/0005`).
25. **learnagement#T-72 + T-73** · Conformité RGPD : annuaire étudiant minimal et purge paramétrable
    des données personnelles (après validation du DPO de l'USMB).
26. **learnagement#T-84** · Droits décrits à un seul endroit, testés et extractibles (après accord
    de Flavien sur le format de lignage).
27. **learnagement#T-83** · Porte de connexion commune CAS / Keycloak (après accord DSI et T-71).
28. **learnagement#T-75 + T-38 + T-64** · Pages APC en préversion avec assistant coupé en prod,
    extraction du RAG hors de l'image Dash, reprise `ai_service` (Ollama / Qdrant dans le seul
    environnement `ia`).
29. **learnagement#T-30 + T-85 + T-86** · `app/importers/` en paquet testé, module Rust
    (PyO3/maturin) pour iCal et matching maquette/EDT, relecture nocturne des liens iCal d'ADE.
30. **learnagement#T-50 + T-65** · Kits multi-langages du `lab/` (dont génération de clients OpenAPI
    si validée) et commande `lab promote`.
31. **learnagement#T-48 + T-49** · Découpage par domaine et réécriture des fichiers géants
    historiques (mobilité, maquettes, imports passant par l'API).

## Déjà dans `upstream/dev` ou déjà ouvert (ne pas reproposer)

- **learnagement#T-76** · Stages limités à la filière : PR #18 déjà reprise par Flavien (`f6ce3eca`).
- **learnagement#T-87 / T-77** · Absences en erreur et comparaison par responsable figée : PR #21
  déjà ouverte sur `upstream/dev`.
- **learnagement#T-81** · `.env` hors des apps et pytest dans Dash : déjà dans `dev` (`6f04cdf2`,
  `c102d6c0`, `8c099855`, `f31bc25f`).
- **learnagement#T-01, T-02, T-24, T-58 à T-62** · Déjà présents dans `dev` ou reprises de `dev`
  vers le fork.

## Écarté par `dev` ou refusé par Flavien (ne jamais proposer)

- **Une seule table de personnes** : refusé le 2026-12-09 (les trois tables restent séparées).
- **Table mère `user`/`account` et colonne `type`** : refusé le 2026-12-11, remplacé par
  `docs/adr/0003-numeros-de-personnes-attribues-par-l-api.md` (`learnagement#T-71`).
- **Alembic (`learnagement#T-74`)** : refusé le 2026-12-10, Flavien garde Flyway et les SQL
  numérotés (`docs/adr/0006-flyway-pour-le-schema.md`).
- **Contrôle des droits dans la base** : refusé le 2026-12-09, reste dans l'API.
- **Noms de branches courts `[BRANCHES]`** : refusé le 2026-12-09, Flavien garde `feature/`,
  `bugfix/`… (`docs/git.md`).
- **PR « visiteur anonyme casse Dash » (`learnagement#T-80`)** : défaut absent de `dev`.
- **Fusion `LNM_universite` / `MOB_partner_university`** : différée par Flavien, sans priorité.
- **Suppression de l'APC** (retrait temporaire sur `dev`) : non proposée telle quelle ; le fork
  propose le mode préversion sans assistant en prod (`learnagement#T-75`).

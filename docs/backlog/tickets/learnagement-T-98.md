# learnagement#T-98 · Répondre à Flavien : ce qu'on lui doit encore
- **Type**: task
- **Priority**: 🟠 important
- **Status**: review — brouillon prêt à relire par l'utilisateur
- **Opened**: 2026-12-12
- **Effort**: XS · **Owner**: @antoine-tena · **Due**: — · **Session**: claude opus low
- **Touches**: aucun fichier ; un mail, envoyé par l'utilisateur
- **Origin**: fil « [URGENT sécurité] Learnagement… » relu le 2026-12-12 : deux réponses de Flavien du 2026-12-11 restées sans retour, et deux engagements du mail du 2026-12-09

Le brouillon est écrit par Claude, relu et envoyé par l'utilisateur ; rien ne part sans son accord.
Court : Flavien prépare deux pré-productions de recette avant les vacances.

- [ ] Remercier pour la validation de la partie 2 ; annoncer la PR de déplacement
      (learnagement#T-82) quand elle est prête, à son rythme
- [ ] Numéros de personnes (`docs/adr/0003-…`) : d'accord ; signaler seulement les deux points
      d'attention (deux ajouts simultanés, ajout hors de l'API), avec la solution retenue
      (transaction verrouillée, contrôle administrateur)
- [ ] Jeton dans les liens et bibliothèque `.env` : dire que le fork a déjà le premier et
      proposer les deux en PR (learnagement#T-95, learnagement#T-96), pour qu'il ne les refasse pas
- [ ] Le détail des alertes par mail, promis le 2026-12-09 (point 3.5, learnagement#T-70)
- [ ] La question c) reformulée, promise après sa lecture de la partie 2 : un client de l'API
      généré par langage depuis `openapi.json`, pour les projets du lab
- [ ] Point 2 du mail du 2026-12-08 resté sans réponse (le front : a, b ou c ; les outils web du
      lab) : rappeler la proposition a) en une ligne ; sans réponse, le fork suit a)

## Brouillon prêt à relire

**Objet :** Re: [URGENT sécurité] Learnagement… — merci pour la PR #22, suite et précisions courtes
**État au :** 2026-12-21

Bonjour Flavien,

Merci pour la fusion de la PR #22 (retrait du jeton dans les URL, `67a5c03b`) le 14 décembre. Voici un point court pour la suite, à ton rythme :

1. **PR de déplacement (`app/` et `lab/`)** : elle est ouverte, https://github.com/FlavienVernier/learnagement/pull/23. Ce sont des déplacements et des chemins mis à jour, sans changement de comportement ; la notice pour le serveur est dans la PR. La suite (découpage des gros fichiers, puis renommages, puis corrections) partira en petites PR séparées, à ton rythme.

2. **Trois sujets déjà prêts sur le fork à suivre en petites PR** (pour que tu ne les refasses pas de ton côté) :
   - **Bibliothèque `.env` par conteneur (`packages/env_manifest/`)** : manifeste TOML déclaratif (`deploy/env.manifest.toml`), zéro dépendance hors bibliothèque standard Python, isolée du reste du projet.
   - **Numéros de personnes uniques sur les 3 tables (ADR 0003)** : d'accord avec ta décision (plus d'`AUTO_INCREMENT`, vue `account_id`, attribution par l'API, pas de table mère ni de colonne `type`). Deux points d'attention couverts : `MAX + 1` dans une transaction verrouillée contre les ajouts simultanés, et contrôle bien visible dans le tableau de bord administrateur pour tout ajout hors API (SQL à la main / import).
   - **Sauvegardes en sidecar** : conteneur incrémental (`restic`, chiffré, dédupliqué), destination configurable via `BACKUP_REPOSITORY` (répertoire local/monté, `sftp:`, `rclone:` ; FTP en clair écarté), instantanés étiquetés par version Flyway pour restaurer puis migrer sur un code plus récent.

3. **Détail des alertes par mail (GlitchTip, promis le 9 déc.)** : auto-hébergé sur le serveur de l'instance (rien ne part chez un tiers), relié au SMTP de l'USMB (webhook optionnel).
   - Déclencheurs : erreur HTTP 5xx, latence p95 > 2 s sur une route, sonde en échec 2 fois de suite (`/`, `/api/health`, Dash), heartbeat manqué de la sauvegarde.
   - Confidentialité : `send_default_pii=False`, filtrage avant envoi des mails, logins, jetons, cookies et corps de requête ; seuls le gabarit de route et l'`user_id` sont conservés.

4. **Question c) reformulée (projets du lab)** : souhaites-tu qu'on génère un client API typé par langage depuis `openapi.json` (via OpenAPI Generator, non commité) pour que les projets du lab (Python, JS/TS, Java, PHP, etc.) appellent l'API sans réécrire les appels à la main ?

5. **Point 2 du mail du 8 déc. (le front : a, b ou c ; outils web du lab)** : pour rappel, la proposition **a)** garde PHP et Dash en production derrière une porte d'entrée commune et place Next.js dans `lab/javascript/nextjs/` (ses pages pouvant monter en prod une à une ensuite). Sans retour contraire de ta part, le fork suit **a)** — tu pourras toujours arbitrer autrement plus tard.

Bonnes fêtes de fin d'année !

Antoine

## Done when
Le mail est envoyé par l'utilisateur ; ses réponses, s'il en vient, sont reportées dans les tickets
et `docs/adr/`.

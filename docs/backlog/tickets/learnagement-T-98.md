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

**Objet :** Re: [URGENT sécurité] Learnagement… — suite partie 2, PR prêtes et précisions courtes

Bonjour Flavien,

Merci pour la validation de la partie 2 et de l'approche en deux temps. Je te sais pris par tes deux pré-productions de recette avant les vacances, donc je fais court :

1. **PR de déplacement (`app/` et `lab/`)** : je la prépare (renommages purs, sans changement de comportement) et je te l'ouvre à ton rythme, dès que tu me diras que c'est bon pour toi.

2. **Numéros de personnes uniques sur les 3 tables** : d'accord avec ta décision (plus d'`AUTO_INCREMENT`, vue `account_id`, attribution par l'API, pas de table mère ni de colonne `type`). Deux points d'attention pris en compte dans l'implémentation :
   - *Deux ajouts simultanés* : l'attribution (`MAX + 1`) passe dans une transaction verrouillée pour éviter toute collision.
   - *Ajout hors API* (SQL à la main / import) : couvert par un contrôle bien visible dans le tableau de bord administrateur si un numéro apparaît dans deux tables.

3. **Jeton dans les liens et bibliothèque `.env`** : ne les refais pas de ton côté.
   - Le retrait du jeton dans les URL (cookie `HttpOnly` / `SameSite=Strict` / `Secure`) est déjà prêt en branche PR sur `dev`, prête à ouvrir dès que tes tests de recette passent.
   - La bibliothèque indépendante de gestion des `.env` par conteneur (manifeste TOML déclaratif, zéro dépendance hors bibliothèque standard Python, isolée dans `packages/env_manifest/`) est aussi prête sur le fork et suivra en PR juste après.

4. **Détail des alertes de production (promis le 9 déc.)** : **GlitchTip** auto-hébergé sur le serveur de l'instance (rien ne part chez un tiers), relié au SMTP de l'USMB (webhook optionnel).
   - Déclencheurs : erreur HTTP 5xx, latence p95 > 2 s sur une route, sonde de disponibilité en échec 2 fois de suite (`/`, `/api/health`, Dash), heartbeat manqué de la sauvegarde.
   - Confidentialité : `send_default_pii=False`, filtrage avant envoi des mails, logins, jetons, cookies et corps de requête ; seuls le gabarit de route et l'`user_id` sont conservés.

5. **Question c) reformulée (projets du lab)** : souhaites-tu qu'on génère un client API typé par langage depuis `openapi.json` (via OpenAPI Generator, non commité) pour que les projets du lab (Python, JS/TS, Java, PHP, etc.) appellent l'API sans réécrire les appels à la main ?

6. **Point 2 du mail du 8 déc. (le front : a, b ou c ; outils web du lab)** : pour rappel, la proposition **a)** garde PHP et Dash en production derrière une porte d'entrée commune et place Next.js dans `lab/javascript/nextjs/` (ses pages pouvant monter en prod une à une ensuite). Sans retour contraire de ta part, le fork suit **a)** — tu pourras toujours arbitrer autrement plus tard.

Bon courage pour tes pré-prods et bonnes fêtes si on ne se recroise pas avant !

Antoine

## Done when
Le mail est envoyé par l'utilisateur ; ses réponses, s'il en vient, sont reportées dans les tickets
et `docs/adr/`.

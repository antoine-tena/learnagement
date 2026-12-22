# learnagement#T-98 · Répondre à Flavien : ce qu'on lui doit encore
- **Type**: task
- **Priority**: 🟠 important
- **Status**: blocked — waiting for la rentrée de janvier 2027 (décision de l'utilisateur, 2026-12-22 : rien pendant les vacances)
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
- [ ] La fuite de l'agenda (learnagement#T-99), présente aussi sur son `dev` : en tête du mail
- [ ] Signalement des failles : lui proposer `SECURITY.md` pour son dépôt, avec le signalement privé
      de GitHub à y activer (celui du fork vient de learnagement#T-183)

- [ ] Relire le brouillon à la rentrée : dates, PR ouvertes, « Bonnes fêtes » à retirer
- [ ] Publier les réponses prêtes aux issues 15 et 6 (fin des ADR 0020 et 0021)
- [ ] Poser les cinq questions de `docs/mrdbf.md`

## Brouillon prêt à relire

**Objet :** Learnagement : le lien d'agenda ADE part chez un tiers (à corriger), et la suite
**État au :** 2026-12-21

Bonjour Monsieur Vernier,

Merci pour la fusion de la PR 22 et pour votre validation de la partie 2. Un point à corriger
d'abord, puis la suite, à votre rythme.

**1. À corriger : l'agenda de la page d'accueil**

Sur `dev`, `front_PHP/views/dashboard/home.php` (ligne 202) lit l'agenda ADE de chacun en passant
par `corsproxy.io`, un service extérieur. À chaque ouverture de l'accueil, ce service reçoit le lien
ADE de la personne, et ce lien suffit pour lire son emploi du temps. La bibliothèque du calendrier
prévient aussi Google Analytics ; l'option `usageStatistics: false` l'arrête.

C'est corrigé dans le fork : l'API lit l'agenda elle-même, et seulement chez ADE. J'ai déjà deux PR
ouvertes chez vous (23 et 24) : voulez-vous que celle-ci passe devant ? En attendant, retirer
l'appel `fetch` de cette page suffit à arrêter la fuite ; l'agenda reste alors vide.

Les liens déjà enregistrés sont passés par ce service. Savez-vous si ADE permet d'en générer un
nouveau et d'annuler l'ancien ?

**2. Les deux PR ouvertes**

- PR 23 : le rangement en `app/` et `lab/`. Seulement des déplacements et des chemins mis à jour ;
  la notice pour le serveur est dans la PR.
- PR 24 : le jeton de connexion n'est plus écrit dans les pages.

**3. Déjà prêt dans le fork, pour que vous n'ayez pas à le refaire**

- Le `.env` par conteneur : une bibliothèque indépendante de Learnagement, comme vous le
  souhaitiez, et un fichier qui dit quel conteneur a besoin de quelle variable.
- Les numéros de personnes : votre solution (plus d'`AUTO_INCREMENT`, vue `account_id`, numéro
  donné par l'API). J'ai traité deux cas en plus : deux ajouts au même moment, et un ajout fait
  hors de l'API, signalé à l'administrateur.
- Les sauvegardes : un conteneur à part, incrémental et chiffré, avec une destination réglable
  (dossier local ou monté, SFTP, ou un autre service). J'ai écarté le FTP simple, qui ne chiffre
  rien.

Je vous les proposerai une par une, après les PR 23 et 24.

**4. Les alertes par mail, promises le 9 décembre**

L'outil (GlitchTip) tourne sur votre serveur, rien ne part ailleurs. Il écrit quand une page plante,
quand une route devient lente (plus de 2 secondes), quand un service ne répond plus deux fois de
suite, ou quand une sauvegarde n'a pas eu lieu. Les noms, mails, mots de passe et jetons sont retirés
avant l'envoi. Il me faut seulement l'adresse qui doit recevoir ces alertes.

**5. Deux questions, sans urgence**

- Le front (point 2 de mon mail du 8 décembre). Je proposais a) : passer le PHP en Next page par
  page, chaque page n'étant remplacée que lorsque la nouvelle fait la même chose. Les autres choix
  étaient b) garder PHP et Dash avec un menu, une apparence et une connexion communs, et c) ne pas
  toucher au PHP. Lequel préférez-vous ?
- Les projets des étudiants (le c) de la question annexe, qui n'était pas clair) : à partir de la
  description de l'API, un outil peut écrire les fonctions d'appel en Python, JavaScript, Java ou
  PHP. Les étudiants n'auraient plus à les écrire à la main. Est-ce utile pour vous, ou
  préférez-vous qu'ils apprennent à le faire ?

Bonnes fêtes de fin d'année,
Antoine TENA

## Done when
Le mail est envoyé par l'utilisateur ; ses réponses, s'il en vient, sont reportées dans les tickets
et `docs/adr/`.

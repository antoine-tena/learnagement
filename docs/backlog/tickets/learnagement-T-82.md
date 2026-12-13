# learnagement#T-82 · Chez Flavien : une PR qui ne fait que déplacer les fichiers

> ⚠ **Pas sûr qu'il faille le faire.** Reprise d'une session en pause (`837dde04-4844-48cc-82ca-ecf6fadce001`),
> retirée le 2026-12-13 ; à confirmer avec l'utilisateur avant de commencer.
>
> Étape suivante notée alors, sur `refactor/t82-move-structure-pr` :
> - vérifier que l'instance de test (projet `learnagement_dev`) répond sur la branche, avec 143 lignes dans
>   `MAQUETTE_module` et 589 dans `CLASS_session`, puis la nettoyer (arrêt, volumes `learnagement_dev_*`) ;
> - compléter la notice (`deploy/`, `launcher/`, `docs/`, `Containerfile`, `mv` côté serveur) ;
> - pousser la branche sur `origin` (fait le 2026-12-13).
>
> Constaté le 2026-12-13 : branche poussée sur `origin` (dernier `21cf6ed8`), aucune PR ouverte ; la notice
> `/tmp/claude-1000/t82-pr-notice.md` et le dossier `/tmp/claude-1000/inst` n'existent plus.

- **Type**: task
- **Priority**: 🟠 important
- **Status**: todo — Flavien a validé la structure le 2026-12-11 ; la PR ne s'ouvre qu'avec l'accord de l'utilisateur
- **Opened**: 2026-12-10
- **Effort**: L · **Owner**: @antoine-tena · **Due**: — · **Session**: claude opus low, refactor/t82-move-structure-pr
- **Touches**: dépôt de Flavien, `dev` (tous les chemins) ; migration non ; contrat d'API non
- **Origin**: mail à Flavien du 2026-12-11, validé par lui le même jour (« j'aime bien l'approche […] je valide ») ; remplace « tout en une fois » (2026-12-09)

Première étape pour que la structure du fork remplace celle de `dev`, validée par Flavien le
2026-12-11 : déplacer, sans rien changer au comportement. Le moment est le sien : il prépare deux
pré-productions de recette avant les vacances. Sans cela, ses fichiers et les nôtres
divergent : un essai de fusion du 2026-12-10 donnait 135 conflits.

- [ ] Après learnagement#T-93 (la structure cible inclut ses commits) : branche depuis
      `upstream/dev` à jour (`upstream` = Flavien, `origin` = le fork), suffixe `-pr`, seulement
      les commits de déplacement ; poussée sur `origin`, jamais sur `upstream`
- [ ] Les déplacements de `docs/moved.md`, par `git mv` ; seuls les chemins changent dans le
      contenu ; pas de découpage de fichiers
- [ ] Notice : anciens et nouveaux chemins, ce qui change sur le serveur, retour arrière
- [ ] Texte de la PR soumis à l'utilisateur avant ouverture

## Tests attendus
| Cas | Attendu |
|---|---|
| Suite de tests avant et après | mêmes tests, mêmes résultats |
| `git diff -M` de la branche | des renommages et des lignes de chemins, rien d'autre |
| Instance lancée depuis la branche, base existante | toutes les applications répondent, données intactes |
| Commandes du lanceur et variables d'environnement | mêmes noms |

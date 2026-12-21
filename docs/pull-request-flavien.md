# Une PR pour Flavien

Une PR vers `upstream/dev` se relit en cinq minutes, sans connaître le fork. Elle se prépare à
partir du ticket du backlog (`docs/backlog/tickets/`), réécrit pour quelqu'un qui ne le voit pas ;
le skill `/repo:upstream-pr` d'ion-repo le fait et montre le texte avant tout envoi.

## Deux PR ouvertes au plus

Jamais plus de deux PR ouvertes en même temps chez Flavien (décidé le 2026-12-21). Il avance de son
côté : plus il y a de PR en attente, plus elles entrent en conflit avec son nouveau code.

- Avant d'en ouvrir une, compter :
  `gh pr list -R FlavienVernier/learnagement --author antoine-tena --state open`.
- À deux, la suivante attend, prête sur sa branche, qu'une des deux soit fusionnée ou fermée.
- Avant d'ouvrir une PR qui a attendu : fusionner `upstream/dev` dans sa branche, relancer ses
  vérifications, mettre son texte à jour.

## La branche

- Créée depuis `upstream/dev` à jour, avec le préfixe de Flavien (`docs/git.md`) et le suffixe
  `-pr` : `feature/`, `enhancement/`, `bugfix/`, `refactor/`, `update/` ou `chore/`
  (`bugfix/token-url-pr`). Jamais les préfixes du fork (`feat/`, `fix/`), jamais `main` ni `develop`.
- Un sujet, un ticket ; seulement les commits de ce sujet, atomiques (10 fichiers au plus).
- Aucun déplacement de dossier du fork (`app/`, `lab/`) tant que Flavien ne l'a pas adopté.

## Le titre

Le titre du ticket, sans son identifiant `learnagement#T-NN`, au format `type(portée): résumé`,
à l'impératif, court, lisible seul (`fix(api): refuser un jeton expiré`). Un `!` après le type
quand une interface casse (`feat(api)!: …`).

## Le corps

Court. Une section vide est supprimée ; seul le Résumé reste toujours.

| Section | Contenu | Source dans le ticket |
|---|---|---|
| Résumé | Le pourquoi d'abord (problème, exemple concret, lien de l'issue), puis ce qui change | `Origin`, but |
| Comment relire | Par où commencer dans le diff, dans quel ordre ; utile au-delà de quelques fichiers | — |
| Comment tester | Les commandes et le résultat attendu de chacune | tableau des cas de test |
| Impact | Variable d'environnement, route de l'API, commande du lanceur, migration | `Touches` |

Au besoin : des captures quand le changement se voit, ce qui est laissé de côté exprès quand un
relecteur le demanderait.

## Ce qui n'y entre pas

Les champs internes (`Session`, `Effort`, `Owner`, `Touches`), l'identifiant du ticket, le
vocabulaire du fork, un mot sur l'organisation du travail. Les chemins sont ceux d'`upstream/dev` :
`docs/moved.md` donne la correspondance avec ceux du fork.

## Avant l'envoi

Le texte est relu par un humain ; la PR n'est ouverte sur le dépôt de Flavien qu'avec son accord.

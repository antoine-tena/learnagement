# Une PR pour Flavien

Une PR vers `upstream/dev` se relit en cinq minutes, sans connaître le fork. Elle se prépare à
partir du ticket du backlog (`docs/backlog/tickets/`), réécrit pour quelqu'un qui ne le voit pas.

## La branche

- Créée depuis `upstream/dev` à jour, suffixe `-pr` (`fix/token-url-pr`) ; jamais `main` ni
  `develop`.
- Un sujet, un ticket ; seulement les commits de ce sujet, atomiques (10 fichiers au plus).
- Aucun déplacement de dossier du fork (`app/`, `lab/`) tant que Flavien ne l'a pas adopté.

## Le titre

Le titre du ticket, sans son identifiant `learnagement#T-NN`, au format des commits
(`fix(api): refuser un jeton expiré`). Il se lit seul dans la liste des PR.

## Le corps

| Section | Contenu | Source dans le ticket |
|---|---|---|
| Quoi | Une ou deux phrases : ce qui change pour l'utilisateur | but du ticket |
| Pourquoi | Le problème d'origine, un exemple concret, le lien de l'issue | `Origin` |
| Comment tester | Les commandes et le résultat attendu de chacune | tableau des cas de test |
| Ce qui change pour toi | Variable d'environnement, route de l'API, commande du lanceur, migration ; « rien » sinon | `Touches` |
| Hors périmètre | Ce qui n'est pas fait, exprès | cases non cochées |
| Captures | Quand le changement se voit | — |

## Ce qui n'y entre pas

Les champs internes (`Session`, `Effort`, `Owner`, `Touches`), l'identifiant du ticket, le
vocabulaire du fork. Les chemins sont ceux d'`upstream/dev` : `docs/moved.md` donne la
correspondance avec ceux du fork.

## Avant l'envoi

Le texte est relu par un humain ; la PR n'est ouverte sur le dépôt de Flavien qu'avec son accord.

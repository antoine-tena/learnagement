# 0002 · Une table mère au-dessus des trois tables de personnes

**Remplacée** le 2026-12-11 par [0003](0003-numeros-de-personnes-attribues-par-l-api.md).

Réponse de Flavien Vernier, 2026-12-10 ; proposition envoyée en retour le 2026-12-11, **sans
réponse à ce jour** pour la colonne `type`.

## Contexte

Étudiants, enseignants et administratifs ont chacun leur table : une fausse manipulation ne doit
pas pouvoir faire d'un étudiant un administratif. Rien n'y garantit alors qu'un login n'existe
qu'une fois. Flavien :

> Posgres doit permettre de faire une table mère « user » et des associations 1-1 sur les tables
> filles, les 3 tables filles […] doivent pouvoir avoir en clé primaire, la clé étrangère venant de
> la table « user ». Le point délicat sera la compatibilité avec MRDBF, mais cette question se
> posera après migration à l'identique.

## Décision

- Une table mère porte le login et le mail, uniques ; les trois tables restent, leur clé primaire
  est la clé étrangère vers la table mère.
- Seulement **après** le passage à PostgreSQL à structure identique (learnagement#T-39).
- La compatibilité avec MRDBF (l'interface générée depuis la structure) se traite alors.

## Proposé à Flavien

La table mère seule accepte le même numéro dans deux tables filles : le compte aurait alors deux
rôles. Une colonne `type`, unique avec l'`id` et reprise dans la clé étrangère de chaque fille,
le refuse sans trigger (essayé le 2026-12-10 sur MySQL 8.4 et PostgreSQL 18).

`user` est un mot réservé de PostgreSQL : le nom proposé est `account`.

## Ce que ça coûte

Les trois tables numérotent leurs lignes chacune de leur côté : il faudra renuméroter des
personnes et toutes les références vers elles (learnagement#T-71).

## Écarté

- Une seule table de personnes : refusé par Flavien.
- L'héritage de PostgreSQL : une contrainte d'unicité ne s'applique pas entre tables héritées.

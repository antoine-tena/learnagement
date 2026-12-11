# 0003 · Les numéros des personnes attribués par l'API, uniques sur les trois tables

Décision de Flavien Vernier, mail du 2026-12-11. Remplace la table mère de
[0002](0002-table-mere-des-personnes.md) et la colonne `type` qui lui avait été proposée.

## Contexte

Étudiants, enseignants et administratifs restent dans trois tables séparées (une fausse
manipulation ne doit pas faire d'un étudiant un administratif). Chaque table numérote ses lignes
par `AUTO_INCREMENT` : le numéro 42 peut être à la fois un étudiant et un enseignant, et rien ne
garantit qu'une personne n'est que dans une table.

La colonne `type` proposée le 2026-12-10 est refusée : elle répète ce que dit déjà la table où se
trouve la personne. Flavien :

> Il faut un système qui garantisse l'unicité des clés sur 3 tables […] l'ajout d'un utilisateur
> se fait via l'API (ou au lancement, mais là les données sont censées être cohérentes à leur
> version). La solution est donc de déléguer cette affectation unique à l'API.

## Décision

- Plus d'`AUTO_INCREMENT` sur les trois tables de personnes.
- Une vue `account_id` réunit les numéros des trois tables, pour le contrôle.
- L'API attribue le numéro d'une nouvelle personne à partir de cette vue (le plus grand + 1).
- Un contrôle du tableau de bord administrateur affiche un avertissement très visible si un
  numéro existe dans deux tables.
- Pas de table mère, pas de colonne `type`. Fonctionne sur MySQL comme sur PostgreSQL.

## Ce que ça coûte

- Les numéros actuels se recouvrent d'une table à l'autre : il faut renuméroter des personnes et
  toutes les références vers elles, une fois.
- Deux ajouts simultanés liraient le même maximum : l'attribution se fait dans une transaction
  qui verrouille (une seule écriture à la fois), sinon le contrôle seul le verrait après coup.
- Un ajout hors de l'API (SQL à la main, import) n'est protégé que par le contrôle.
- L'unicité du login et du mail entre les tables reste à part (triggers de
  `V0.4.3__person_in_one_table.sql` dans le fork).

## Écarté

- Table mère `user`/`account` ([0002](0002-table-mere-des-personnes.md)) : seule, elle accepte le
  même numéro dans deux tables filles.
- Colonne `type` dans la clé étrangère : information en double (Flavien, 2026-12-11).
- Une seule table de personnes : refusé le 2026-12-09.

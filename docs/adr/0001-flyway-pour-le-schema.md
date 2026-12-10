# 0001 · Les évolutions du schéma passent par Flyway

Réponse de Flavien Vernier, 2026-12-10.

## Contexte

Le fork avait retenu Alembic, faute de réponse nette. Flavien :

> Pour l'évolution de BD, Flyway avait été sélectionné, d'où les SQL numéroté. On restera sur cet
> outil.

## Décision

Les migrations restent des fichiers SQL numérotés `V<version>__<description>.sql`, appliqués par
**Flyway**. SQLAlchemy reste la couche d'accès de l'API, sans Alembic.

## Ce qu'il faut comprendre

Flyway n'était branché nulle part au 2026-12-10 : les fichiers suivaient seulement sa règle de
nommage, et c'est le lanceur qui les appliquait à la première initialisation de MySQL. Le brancher
est learnagement#T-88.

## Écarté

Alembic : refusé par Flavien.

# 0022 · Les requêtes de l'API s'écrivent en SQL, avec des paramètres liés

Décidé le 2026-12-22 (learnagement#T-160).

## Contexte

Une quinzaine de commentaires attendaient « SQLAlchemy Core » pour réécrire les requêtes.
SQLAlchemy est là : il ouvre les connexions, gère les transactions et lie les paramètres. Restait
à choisir comment on écrit une requête : en SQL, ou en objets Python (SQLAlchemy Core).

## La règle

1. Une requête est un **texte SQL**, dans une constante au nom terminé par `_SQL`.
2. Toute valeur passe par un paramètre lié `:nom`. Jamais de valeur dans une f-string.
3. Une partie qui varie (un filtre facultatif, un ordre) se choisit entre des textes constants du
   code, jamais à partir de ce que l'utilisateur envoie.
4. La requête s'exécute à l'identique sur MySQL et PostgreSQL : alias et colonnes à majuscules
   entre guillemets doubles (`"hCM"`), pas d'accents graves, `COALESCE` et non `IFNULL`. Ce que les
   deux moteurs n'écrivent pas pareil passe par les fonctions communes de l'API (`core/sql.py`, et
   celles de learnagement#T-39), pas par un `if` dans la route.
5. Une route construit un `SQLRequest`, avec ses droits, et le passe à `db_request`.

L'ancienne écriture `%(nom)s` marche toujours. On la remplace quand on touche la requête, sans
passe générale.

## L'exemple

`app/api/domains/maquette_module/updates.py` suit la règle :

```python
UPDATE_MODULE_SQL = """
    UPDATE MAQUETTE_module
    SET id_responsable = :id_responsable
    WHERE id_module = :id_module
"""

request = SQLRequest(
    request=UPDATE_MODULE_SQL,
    params={"id_responsable": data["id_responsable"], "id_module": id_module},
    allowedRolesRequester={
        "roles": ["responsable_etudes"],
        "predicate": is_current_user_module_responsible,
    },
)
return db_request(current_user, request)
```

## La comparaison

Faite sur `update_session`, la plus longue des quatre routes de ce fichier.

| | SQL et `:nom` | SQLAlchemy Core |
|---|---|---|
| Lisibilité | se colle tel quel dans phpMyAdmin | il faut connaître Core en plus du SQL |
| Avant d'écrire | rien | décrire trois tables, en double des migrations |
| Typage | aucun sur les colonnes | noms de colonnes vérifiés, pas le type des lignes rendues |
| Injection | sûr si la valeur est liée | sûr |
| PostgreSQL | même texte | cite les noms à majuscules : `"CLASS_session"` |

Le dernier point casserait la requête : le schéma PostgreSQL crée `CLASS_session` sans guillemets,
donc `class_session`, et `"CLASS_session"` n'existe pas. Il faudrait `quote=False` sur chaque table.

## Ce que ça coûte

- Une faute dans un nom de colonne ne se voit qu'à l'exécution : une route a besoin d'un test qui
  joue sa requête.
- Deux écritures de paramètres coexistent, `:nom` et `%(nom)s`.

## Écarté

- Tout passer en Core : des dizaines de requêtes à réécrire, et le SQL a une valeur pour apprendre.
- Les deux selon le cas : chacun choisirait, ce qui est la situation de départ.
- L'ORM de SQLAlchemy : mêmes raisons, avec une couche de plus.

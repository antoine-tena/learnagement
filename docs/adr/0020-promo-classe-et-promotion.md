# 0020 · « Promo » : la classe d'une année d'étude, et la promotion diplômée

Décidé sur le fork le 2026-12-22. Le fork la suit sans attendre ; la réponse à
l'[issue 15](https://github.com/FlavienVernier/learnagement/issues/15) partira avec learnagement#T-98.

## Contexte

Une ligne de `LNM_promo` est une filière, un statut, une année d'étude (3, 4 ou 5), un site et un
parcours : « 4e année d'IDU, sous statut étudiant, à Annecy ». Elle porte les UE, les groupes et un
responsable. Elle ne porte **aucune année scolaire** : la même ligne sert tous les ans, et un
étudiant en change en passant dans l'année supérieure.

À l'université, une promotion est le groupe entré ensemble, qui garde son nom jusqu'au diplôme. Le
glossaire traduisait `LNM_promo` par `cohort`, qui a ce sens-là : c'était un contresens.

## Décision

Deux notions, deux mots :

| Notion | Français | Code | Aujourd'hui |
|---|---|---|---|
| Une année d'étude d'une filière, avec ses UE et ses groupes | classe | `program_year` | `LNM_promo` |
| Les étudiants diplômés la même année | promotion | `graduating_cohort` | n'existe pas |

- Ni `promo` ni `cohort` seuls dans un nom nouveau : on ne saurait pas lequel des deux. Les noms
  publiés (`id_promo`, `/promos`) restent jusqu'à learnagement#T-91.
- L'année scolaire reste un troisième mot, `school_year`. « La 4e année d'IDU en 2026-2027 » est un
  couple `program_year` et `school_year`, à enregistrer avec learnagement#T-144.
- Aucune table `graduating_cohort` n'est créée. Le passage d'année (learnagement#T-145) dira s'il
  en faut une : la promotion d'un redoublant ne se déduit pas de sa seule classe.
- Aucune table, route ni colonne n'est renommée ici. La liste est dans learnagement#T-91.

## Ce que ça coûte

- Jusqu'au renommage, le glossaire et la base ne disent pas le même mot.
- `id_promo` est dans l'API et le lien CAS : le renommage est un changement d'interface.

## Écarté

- Un seul mot, `cohort` : le contresens signalé.
- `class` ou `LNM_classe` (proposé dans l'issue) : `class` est réservé en Python, en PHP et en
  JavaScript, et le préfixe `CLASS_` désigne déjà les séances. Le français « classe » est gardé.
- `level`, « niveau » : une ligne est aussi un site, un statut et un parcours, et `APC_niveau`
  prend déjà le mot.
- `year_group` : se confond avec `student_group`, les groupes de TD et de TP.

## Réponse à l'issue 15, prête à envoyer

> Bonjour, tu as raison : `LNM_promo` contient une année d'étude d'une filière (IDU 4,
> FISE, Annecy), et un étudiant en change chaque année. Nous proposons de séparer deux notions : la
> **classe**, `program_year` dans le code, pour ce que contient `LNM_promo` ; la **promotion**,
> `graduating_cohort`, pour les diplômés d'une même année, qui n'existe pas encore en base. Nous
> évitons `classe` dans les noms de tables, parce que le préfixe `CLASS_` désigne déjà les séances.
> Le renommage de la table et de `id_promo` touche l'API et le lien avec le CAS : il se fera en une
> seule fois, après le passage à PostgreSQL. Flavien, est-ce que ces deux mots te conviennent ?

# 0021 · Le semestre est porté par l'UE

Décidé sur le fork le 2026-12-22. Le fork la suit sans attendre ; la réponse à
l'[issue 6](https://github.com/FlavienVernier/learnagement/issues/6) partira avec learnagement#T-98.

## Contexte

`MAQUETTE_module.id_semestre` porte le semestre. L'UE (`MAQUETTE_learning_unit`) n'en a pas, alors
que son code le dit (`UE501`, semestre 5). Un module peut appartenir à plusieurs UE
(`MAQUETTE_module_as_learning_unit`), donc à plusieurs classes, mais n'a qu'un semestre.

## Les chiffres

Comptés le 2026-12-22 dans les données libres ; la commande est en bas. Les deux jeux (`small_set`
et `Polytech_Annecy_Chambery`) donnent les mêmes nombres, car ils partagent la même maquette.

| Constat | Nombre |
|---|---|
| modules | 143 |
| UE, toutes d'IDU (3 classes) | 18 |
| modules reliés à une UE | 67 |
| modules sans UE | 76 |
| modules reliés à plusieurs UE | 0 |
| UE dont les modules ont des semestres différents | 1 |
| modules dont le semestre contredit leur UE | 1 (`INFO101`, S1, dans `UE501`) |

Un module donné en S5 pour une formation et en S7 pour une autre **n'existe pas** dans ces données.
Elles ne prouvent pas qu'il n'existe nulle part : seules les UE d'IDU y sont saisies. L'intitulé
« Anglais » revient dans plusieurs semestres, mais avec un code par semestre (`LANG501`, `LANG601`).

## Décision

- Le semestre passe sur l'UE : `id_semestre` dans `MAQUETTE_learning_unit`, obligatoire. Une UE se
  valide dans un seul semestre, et les données le confirment pour 17 UE sur 18.
- Le lien entre modules et UE reste multiple. L'issue propose une clé étrangère du module vers une
  seule UE : cela interdirait de partager un module entre deux formations.
- Le semestre d'un module se lit par son UE. Donné en S5 ici et en S7 là, il a deux UE.
- `MAQUETTE_module.id_semestre` ne part que **quand tous les modules ont une UE** : aujourd'hui, 76
  modules sur 143 perdraient leur semestre.
- Pas de migration à part : la même que learnagement#T-144, qui refait ces tables. Le semestre suit
  l'UE dans la version de maquette choisie là-bas ; il n'a pas de date à lui.

La migration remplit le semestre d'une UE quand tous ses modules sont d'accord. Sinon elle s'arrête
et nomme l'UE : c'est à une personne de dire si `INFO101` est mal rangé.

## Ce que ça coûte

- Les requêtes qui lisent `MAQUETTE_module.id_semestre` (maquette, charges, APC, contrôles) passent
  par l'UE. Un module de deux UE donne deux lignes, à compter une fois dans les totaux.
- D'ici là, module et UE peuvent toujours se contredire.

## Écarté

- Le laisser sur le module : l'erreur constatée reste possible, et le partage entre semestres non.
- Le mettre sur le lien entre module et UE : les modules d'une même UE pourraient se contredire.
- Le garder aux deux endroits avec un trigger : deux sources pour un même fait.

## Réponse à l'issue 6, prête à envoyer

> Bonjour, tu as raison sur le fond : le semestre appartient à l'UE. Dans les données libres,
> 17 UE sur 18 ont tous leurs modules dans le même semestre, et la seule exception ressemble à une
> erreur de saisie (`INFO101`, S1, rangé dans `UE501`). Nous proposons donc `id_semestre` sur
> `MAQUETTE_learning_unit`. Deux précisions : le lien entre modules et UE reste multiple, pour
> qu'un module puisse servir à deux formations ; et la colonne du module reste tant que des modules
> n'ont pas d'UE (76 sur 143 aujourd'hui). Ce sera fait avec la gestion des maquettes par année,
> qui touche les mêmes tables. Flavien, est-ce que cela te convient, et connais-tu un module donné
> dans deux semestres différents selon la formation ?

## La commande de comptage

Le script ci-dessous, enregistré dans `/tmp/count_semesters.py`, se lance depuis la racine :

    python3 -I /tmp/count_semesters.py \
        database/open-data/Polytech_Annecy_Chambery/V0.3.8__data_Polytech_Annecy_Chambery.sql

```python
import pathlib, re, sqlite3, sys

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE promo (id, id_filiere, id_statut, annee);
CREATE TABLE ue (id, code, nom, id_promo);
CREATE TABLE module (id, code, nom, ects, id_discipline, semestre);
CREATE TABLE lien (id_module, id_ue);
""")
TABLES = {"LNM_promo": ("promo", 4), "MAQUETTE_learning_unit": ("ue", 4),
          "MAQUETTE_module": ("module", 6), "MAQUETTE_module_as_learning_unit": ("lien", 2)}
for line in pathlib.Path(sys.argv[1]).read_text().splitlines():
    found = re.match(r"INSERT INTO `(\w+)` VALUES (\(.*\));$", line)
    if found and found[1] in TABLES:
        table, width = TABLES[found[1]]
        row = db.execute("SELECT " + found[2].replace("\\'", "''")[1:-1]).fetchone()
        db.execute(f"INSERT INTO {table} VALUES ({','.join('?' * width)})", row[:width])
J = "lien JOIN module ON module.id = id_module JOIN ue ON ue.id = id_ue JOIN promo ON promo.id = id_promo"
for label, sql in {
    "modules": "SELECT COUNT(*) FROM module",
    "UE": "SELECT COUNT(*) FROM ue",
    "liens": "SELECT COUNT(*) FROM lien",
    "modules reliés": "SELECT COUNT(DISTINCT id_module) FROM lien",
    "modules sans UE": "SELECT COUNT(*) FROM module WHERE id NOT IN (SELECT id_module FROM lien)",
    "modules dans plusieurs UE": "SELECT COUNT(*) FROM (SELECT 1 FROM lien GROUP BY id_module HAVING COUNT(*) > 1)",
    "UE à cheval sur plusieurs semestres": f"SELECT COUNT(*) FROM (SELECT 1 FROM {J} GROUP BY id_ue HAVING COUNT(DISTINCT semestre) > 1)",
    "semestre du module hors de l'année de l'UE": f"SELECT COUNT(*) FROM {J} WHERE (semestre + 1) / 2 <> annee",
    "semestre du module différent du code de l'UE": f"SELECT COUNT(*) FROM {J} WHERE semestre <> CAST(substr(ue.code, 3, 1) AS INT)",
    "UE sans module": "SELECT COUNT(*) FROM ue WHERE id NOT IN (SELECT id_ue FROM lien)",
    "promos qui ont une UE": "SELECT COUNT(DISTINCT id_promo) FROM ue",
}.items():
    print(f"{db.execute(sql).fetchone()[0]:4}  {label}")
```

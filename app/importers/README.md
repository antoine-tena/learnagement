# Imports par scraping

Récupère des données depuis l'intranet de Polytech et les services de l'USMB, avec Chrome et le
compte de la personne qui lance la commande.

```bash
cd app/importers
uv sync
uv run learnagement-scraping --help
uv run learnagement-scraping disciplines
```

| Commande | Ce qu'elle fait |
|---|---|
| `disciplines` | Enregistre les disciplines dans `MAQUETTE_discipline` |
| `semestres` | Enregistre les semestres dans `LNM_semestre` |
| `enseignants` | Crée les enseignants dans `LNM_enseignant` (service et décharge à 0, à compléter) |
| `etudiants` | Exporte le trombinoscope dans `out/` |
| `modules` | Exporte les fiches dans `out/` et met à jour les heures de `MAQUETTE_module` |
| `profil` | Exporte le profil de l'étudiant connecté dans `out/` |
| `notes` | Exporte son relevé de notes dans `out/` |
| `stages` | Exporte ses polypoints et ses stages dans `out/` |
| `ical-sync` | Relit les agendas ADE et écrit un instantané JSON par changement |
| `ade-import` | Envoie le dernier instantané de chaque agenda à l'API (séances prévues) |
| `matching` | Compare la maquette, les heures saisies et l'emploi du temps d'un module |

Les commandes qui enregistrent des données appellent les routes d'import de l'API (jamais la base
directement) et lisent `LEARNAGEMENT_API_URL` et `LEARNAGEMENT_API_TOKEN` dans l'environnement ou
un `.env`.

`out/` contient des données personnelles : ce dossier est ignoré par git et ne doit pas être
partagé.

## L'emploi du temps d'ADE

```bash
uv run learnagement-scraping ical-sync --links-file <liens.json> --snapshots-dir <dossier>
LEARNAGEMENT_API_URL=… LEARNAGEMENT_API_TOKEN=… \
  uv run learnagement-scraping ade-import --snapshots-dir <dossier>
```

Le jeton est celui d'un administratif (il expire au bout de `SESSION_TIMEOUT` secondes) : la
commande se lance à la main, la synchronisation de nuit ne l'appelle pas.

L'API reconnaît chaque séance par son identifiant iCal : repasser le même instantané n'écrit rien.
Une séance déplacée garde son ancien horaire (`EXT_seance_planned_move`) ; une séance à venir
absente de l'agenda est marquée annulée, jamais effacée ; une séance passée reste telle quelle. Si
l'instantané retire plus de dix séances et plus de la moitié de celles à venir, il est tenu pour
partiel et rien n'est annulé (`--allow-mass-cancellation` pour confirmer). Un instantané plus
ancien que le dernier importé est refusé.

Ce qui est reconnu, sans rien deviner :

| Élément | Règle |
|---|---|
| module | le code (`INFO732`, `INFO732_IDU`) du titre ; entre deux filières, les groupes de la séance tranchent |
| type | entre parenthèses, sinon le seul type connu écrit en toutes lettres (`EXAMEN` = `Exam`, `PROJET` = `PROJ`) |
| groupe | le nom du groupe, sans tirets ni casse ; `IDU-4-Promo` = `IDU4` |
| enseignant | « NOM Prénom » ou « Prénom NOM », sans accents ni « (provisoire) » |

Le reste est gardé avec son texte et une raison, et se consulte par
`GET /import/ade/unrecognized`.

## Comparer maquette, saisie et emploi du temps

Pour un module et une année scolaire, les heures CM, TD et TP de la maquette, celles saisies par un
enseignant dans Learnagement et celles de l'emploi du temps ADE, avec leurs écarts (« mesuré moins
maquette »). La commande ne lit que des fichiers locaux, sans toucher à la base. Méthode et premiers
scripts de xio et de Maxence (maxencels576).

```bash
cd app/importers/scripts
uv run learnagement-scraping matching --year 2026-2027 --module INFO732_IDU --teacher 8
uv run --with matplotlib learnagement-scraping matching --year 2026-2027 --module INFO732_IDU \
  --format csv --out scrapped_data/ecarts.csv --images scrapped_data/visus
```

| Fichier lu | D'où il vient | Autre place |
|---|---|---|
| `scrapped_data/idu_maquette.json` | `scrape_maquette.py` | `--maquette` |
| `scrapped_data/learnagement.json` (avec `--teacher`) | export JSON de la base (phpMyAdmin) | `--export` |
| `snapshots/<FILIERE>/*/edt.json` | `ical2json.py` | `--edt`, `--filiere` (défaut `IDU`), `--data-dir` |

- L'année d'une séance est celle du projet ADE que porte son identifiant, sinon celle de sa date
  (du 1er septembre au 31 août). La commande prend l'instantané le plus récent qui contient l'année.
- La maquette et l'export sont ceux qu'on lui donne : pour une autre année, donner ses fichiers.
- Sans `--teacher`, seuls la maquette et l'emploi du temps sont comparés.
- Le module porte son suffixe `_IDU` ou `_PACY` (les seuls que le rapprochement sait lire).
- La sortie et l'export de la base portent des noms : ils restent hors de git (`scrapped_data/`).

## Scripts autonomes

`scripts/` garde tels quels les scripts de l'équipe, hors du paquet et de ses règles (ruff, mypy),
pour que leurs auteurs puissent continuer à les faire évoluer. On les lance depuis `scripts/`, et
leurs sorties (emplois du temps, maquettes, cache) y restent, ignorées par git :

```bash
cd app/importers/scripts
uv run python scrape_maquette.py -o idu_maquette.json   # catalogue des formations USMB -> JSON
uv run python ical2json.py fetch <URL ADE ou fichier.ics> --filiere IDU   # -> snapshots/IDU/
```

## Tests

```bash
uv run pytest
uv run mypy
uv run ruff check .
```

Les tests lisent de petites pages fictives et n'utilisent ni réseau, ni navigateur, ni base.

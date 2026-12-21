# Git

- main → Production / last stable ;
- prerelease → Préparation d'une version ;
- dev → Intégration des développements ;
- feature/ → nouvelles fonctionnalités ;
- enhancement/ → Amélioration d'une fonctionnalité existante (sans en créer une nouvelle) ;
- bugfix/ → corrections de bugs ordinaires ;
- hotfix/ → corrections urgentes en production (clone de prerelease) ;
- refactor/ → amélioration du code sans changement fonctionnel ;
- update/ → mises à jour (bibliothèques, documentation, configuration) ;
- chore/ → Tâches de maintenance diverses (nettoyage, configuration, CI/CD...)

## Les branches des étudiants

Depuis le fork (remote `upstream` : le dépôt de Flavien), cette commande dit, pour chaque branche
qui n'est pas entièrement dans `origin/develop` : son dernier auteur et sa date, les commits qui
restent à reprendre, les numéros de migration déjà pris chez nous, les conflits qu'un merge aurait,
les fichiers déplacés chez nous ([moved.md](moved.md)). Elle récupère les branches puis ne fait que
lire : rien n'est écrit chez Flavien ni à un étudiant.

```bash
python3 .github/scripts/student_branches.py            # --full : listes entières ; --no-fetch
python3 .github/scripts/student_branches.py --all      # avec les branches déjà traitées
```

Un commit est repris quand un commit de notre histoire le cite par une ligne `Repris de <sha>` :
l'écrire dans chaque reprise. Une branche examinée se note ensuite avec sa décision ; elle n'est
plus signalée tant qu'elle n'avance pas :

```bash
python3 .github/scripts/student_branches.py --mark feature/x --decision "écartée : …"
```

La décision s'ajoute à `.github/student-branches.toml`, à commiter, sans nom de personne ni adresse
mail. Les tests de la commande : `uv run pytest .github/scripts`.

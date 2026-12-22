# Backlog

Tout ce qui reste à faire sur Learnagement, en une seule liste ordonnée par priorité. Commencé
le **2026-10-30**. Comment écrire un ticket : [how-to.md](how-to.md) ; les tickets fermés sont
dans [done.md](done.md), ce qui a été écarté dans [rejected.md](rejected.md). **Rien d'autre
n'est ouvert.**

North star: **Learnagement in service**.

**Next free: learnagement#T-216.**

Open tickets, one line each: `ion repo backlog`.

## Releases

None planned yet (`/repo:backlog plan`).

**Pas de release tant qu'un numéro de migration plus petit reste sur une branche.** Les migrations
`V0.5.9` à `V0.5.16`, réservées à des branches du 2026-12-22, arrivent dans `develop` dans le désordre
(`V0.5.12` la première). Flyway refuse une migration dont le numéro est inférieur à la dernière
appliquée : une release coupée trop tôt bloquerait la suivante. Avant d'en couper une, vérifier que
chaque numéro réservé est dans `develop`, ou abandonné :

```bash
git fetch origin && git branch -a --no-merged origin/develop
ls database/migrations | sort -V | tail -9
```

La même chose vaut pour une instance de développement gardée entre deux fusions : elle se remet à zéro,
ou attend que tous les numéros soient arrivés. Ce paragraphe s'efface avec le dernier numéro.

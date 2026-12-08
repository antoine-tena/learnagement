# learnagement#T-63 · Reprendre le socle Kubernetes
- **Type**: task
- **Priority**: 🟡 normal
- **Status**: in progress — branch feat/t63-kubernetes, since 2026-12-08
- **Opened**: 2026-12-08
- **Effort**: L · **Owner**: @antoine-tena · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `deploy/kubernetes/`, `docs/kubernetes/`, `tests/integration/`, `.github/workflows/kubernetes-images.yml` ; migration non ; contrat d'API non
- **Origin**: `origin/feature/orchestration` 2688bf41 (ZANA-JB)

Source figée : `git log --no-merges 2688bf41 --not 44441b77 6b6d3f62` (4 commits, 43 fichiers).

- [ ] `kubernetes/` et `docker/kubernetes/` → `deploy/kubernetes/` (`Containerfile`, chemins du fork) ;
      `python validate_base.py` passe
- [ ] Les documents → `docs/kubernetes/`, reliés à `docs/README.md`, chemins corrigés
- [ ] Les tests d'intégration adaptés aux chemins du fork ; ceux sans base passent
- [ ] Le workflow des images ne se lance qu'à la main (`workflow_dispatch`) : rien n'est publié par un push
- [ ] Aucun secret dans les manifestes ; aucun `.env` dans une image

## Règles communes du report
- Source figée : `origin/dev` au commit `44441b77`, base commune `0b17a19b`. Lire le changement par
  `git diff 0b17a19b 44441b77 -- <ancien chemin>` et `git log 0b17a19b..44441b77 -- <ancien chemin>` ;
  correspondance des chemins : `docs/moved.md` (`backend_python/` → `app/api/`, `front_PHP/` →
  `app/web/`, `front_DashPlotly/` → `app/dashboards/`, `docker/`, `docker_compose.py`, `env.py`,
  `config.py`, `Learnagement.py` → `launcher/` et `deploy/`).
- Reporter le comportement, pas le texte : dans les fichiers découpés du fork, avec ses règles.
  Deux corrections du même défaut : garder la plus sûre, sans perdre un cas couvert par l'autre.
- Une route, un champ JSON, une clé d'URL ou une variable d'environnement de Flavien garde son nom.
- Chaque commit cite sa source dans son corps : `Repris de <sha> (<auteur>).`
- Ne pas toucher au `README.md` ni au `CLAUDE.md` de la racine : écrire les lignes à y ajouter dans
  la section « Pour le README » de ce ticket, l'orchestrateur les y met.
- Finir par la section « Bilan » de ce ticket : chaque commit source concerné, reporté, déjà
  présent (où) ou écarté (pourquoi). Rien n'est écarté en silence.

## Pour le README

## Bilan

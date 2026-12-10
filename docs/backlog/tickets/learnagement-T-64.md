# learnagement#T-64 · Reprendre le service IA (Ollama, Qdrant, routeur de questions)
- **Type**: task
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-08
- **Effort**: L · **Owner**: @antoine-tena · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `app/assistant/`, `app/dashboards/apc_dash/`, `deploy/`, `launcher/` ; migration non ; contrat d'API non
- **Origin**: `origin/feature/ai-chat` 5bc598af (Mohamed Omar Hajri), même contenu que `feature/ai-service`

Source figée : `git log --no-merges 5bc598af --not 44441b77 6b6d3f62` (3 commits). Après
learnagement#T-59 et learnagement#T-61, qui touchent les mêmes dossiers.

Flavien attend la proposition du groupe IDU 5 sur l'IA, annoncée pour février ou mars 2027
(2026-12-09) : relire la leur avant de reprendre, et ne pas figer d'architecture avant.

- [ ] `ai_service/` → `app/assistant/service/`, projet uv, tests portés avec les mêmes valeurs attendues ;
      la recherche FAISS existante (`learnagement_assistant`) reste à côté
- [ ] Les conteneurs (service, Ollama, Qdrant, option GPU) en fragments compose, dans un
      environnement `ia` seulement : ni `dev` ni `prod` ne les lance (test)
- [ ] Les variables dans `deploy/env.*`, la clé de Qdrant générée, aucun port publié hors de la machine
- [ ] Le banc d'essai et ses résultats repris ; marqués générés dans `.gitattributes`
- [ ] La branche retire l'ancien assistant de Dash : ici il reste tant que le service ne le remplace
      pas à l'écran ; l'écrire dans le bilan
- [ ] `Doc/ai_service/README.md` → `docs/assistant.md`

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

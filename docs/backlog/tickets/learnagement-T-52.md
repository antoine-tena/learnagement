# learnagement#T-52 · Une production prête pour la charge
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: in progress — branch feat/t52-prod-readiness-perf, since 2026-12-11
- **Opened**: 2026-11-17
- **Effort**: L · **Owner**: — · **Due**: —
- **Origin**: architecture cible (`docs/architecture.md`), lecture du code, 2026-11-17

Le serveur sature déjà, selon Flavien. Le code montre des suspects : Dash lancé avec 2 processus
qui chargent chacun PyTorch par le RAG (learnagement#T-38), l'API qui relance sa suite de tests et `uv sync` à
chaque démarrage, production comprise (`app/api/container/entrypoint.sh`), le code monté en volume
dans les conteneurs.

- [ ] Mesurer la mémoire et le processeur de chaque conteneur
- [x] Des images construites en CI ; plus de tests ni d'installation au démarrage
- [ ] Une API sans état, lancée en plusieurs copies derrière la porte d'entrée (learnagement#T-41)
- [ ] Une file de tâches persistée pour les exports Excel, les imports et l'assistant
  ([OUT-OF-REQUEST]) ; pas critique selon Flavien (2026-12-09) : pas d'import direct en base en
  production, sauvegardes de l'ordre de la seconde
- [ ] OpenTelemetry pour les traces et les métriques, journaux structurés (learnagement#T-13)
- [x] Une limite de mémoire par conteneur, des sondes de santé (learnagement#T-06)

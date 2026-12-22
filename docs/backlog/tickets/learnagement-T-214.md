# learnagement#T-214 · Les journaux ont une durée de vie limitée
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-22
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/web/`, `deploy/compose/`, `launcher/compose.py`, `docs/prod.md`, `docs/legal/` ; migration non ; contrat d'API non
- **Origin**: learnagement#T-186 et learnagement#T-185, 2026-12-22

Les journaux portent des adresses IP et des numéros d'utilisateur, et rien ne les efface. Ils
grossissent aussi sans limite : `docs/runbook.md` fait vider ceux d'Apache à la main quand le disque
est plein.

Relu le 2026-12-22 :

- Apache écrit `other_vhosts_access.log` dans `deploy/log/php/`, un dossier de la machine : il survit
  aux conteneurs, et l'image n'a ni rotation ni tâche planifiée.
- Aucun service compose n'a de bloc `logging`. Le reste dépend du moteur : avec docker, un fichier
  par conteneur sans limite ; avec podman et `journald`, le réglage du serveur, que Learnagement ne
  connaît pas.

- [ ] Un réglage, `LOG_RETENTION_DAYS`, dans `deploy/env.skeleton` et `deploy/env.manifest.toml` ;
      proposition : 180 jours, à faire valider par le DPO
- [ ] Les fichiers d'Apache tournent chaque jour et ceux qui dépassent la durée sont supprimés, sans
      redémarrer le site
- [ ] Les conteneurs : une taille limite par service, sous docker et sous podman ; pour `journald`,
      le réglage du serveur à poser, écrit dans `docs/prod.md`. Une limite de taille n'est pas une
      durée : dire ce que chacune garantit
- [ ] Regarder aussi la durée des erreurs dans GlitchTip
- [ ] « Vos données » (`logs`, français et anglais), `docs/legal/README.md`, `conservation.md` et le
      carnet disent la durée réelle

## Tests attendus
| Cas (`LOG_RETENTION_DAYS=180`, aujourd'hui 2026-12-22) | Attendu |
|---|---|
| Journal du 2026-06-24 (181 jours) | supprimé |
| Journal du 2026-06-25 (180 jours) | gardé |
| Journal du jour | gardé, Apache continue d'y écrire |
| Réglage à `0` ou non numérique | refusé au démarrage |
| Compose assemblé, en dev et en prod | chaque service a sa limite |

## Files

- `app/web/compose.yaml` — edit (`./log/php:/var/log/apache2`)
- `app/web/container/apache.conf`, `ssl.conf` — edit

## Done when

Sur une instance jetable, un journal daté de plus de 180 jours disparaît seul, et la page « Vos
données » dit cette durée.

# learnagement#T-114 · Reprendre le Kubernetes de mariem
- **Type**: task
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: L · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `deploy/kubernetes/`, `docs/kubernetes/`, `app/web/utils/session.php`, `app/api/auth/` ; migration non ; contrat d'API non
- **Origin**: branche `feature/orchestration` de Flavien, 13 commits de mariem jusqu'au 2026-12-18

Le fork n'a que le socle de ZANA-JB (learnagement#T-63). Depuis, mariem l'a fait tourner en local :
passerelle, sessions PHP partagées, montée en charge automatique, tests de charge et de pannes.
learnagement#T-89 proposerait à Flavien une version dépassée.

## Pistes, à choisir ou à remplacer

- [ ] Bilan commit par commit : repris, déjà couvert (l'initialisation de la base,
      learnagement#T-66), écarté
- [ ] Redis ou Valkey : un seul choix, avec learnagement#T-101
      Décidé le 2026-12-22 (learnagement#T-101) : les limites de l'API sont comptées dans la base,
      elles ne demandent ni Redis ni Valkey avec plusieurs réplicas (mêmes `JWT_SIGNING_KEY` et
      base pour tous). Reste à choisir pour les sessions PHP seules.
- [ ] Ses scripts sont en PowerShell : les garder, les doubler, ou les réécrire en Python ?
- [ ] L'image Kubernetes du web ne se construit pas (PHP 8.5, extension `dom`, vu le 2026-12-21)
- [ ] Lui en parler avant, et garder son nom dans les commits

## Files

- `deploy/kubernetes/base/` — edit
- `deploy/kubernetes/validate_base.py` — edit
- `docs/kubernetes/kubernetes-readiness.md` — edit

## Done when

Le bilan est écrit, `validate_base.py` passe, et l'application démarre sur un cluster local (kind ou
minikube) avec deux copies du web et de l'API.

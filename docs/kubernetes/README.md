# Kubernetes

Le socle Kubernetes de Learnagement : une base Kustomize, quatre images, des contrôles statiques et les
documents de passation de l'orchestration (novembre 2026, repris de `origin/feature/orchestration`,
learnagement#T-63). **Rien n'est déployé** : les images restent des placeholders, aucun cluster n'a servi.

## Où est quoi

| Quoi | Où |
|---|---|
| Les manifestes (Namespace, ConfigMap, MySQL, API, trois fronts, politiques réseau) | [`deploy/kubernetes/base/`](../../deploy/kubernetes/base/README.md) |
| Les `Containerfile` des quatre images, leur construction | [`deploy/kubernetes/`](../../deploy/kubernetes/README.md) |
| Le contrôle statique : `uv run --project deploy/kubernetes python deploy/kubernetes/validate_base.py` | `deploy/kubernetes/validate_base.py`, `validation/` |
| Les tests de contrat entre services : `uv run --project tests/integration pytest tests/integration` | `tests/integration/` |
| Le workflow des images, lancé à la main seulement | `.github/workflows/kubernetes-images.yml` |

## Les documents

- [Guide de livraison](release-delivery-guide.md) : l'orchestration technique de bout en bout.
- [Préparation Kubernetes](kubernetes-readiness.md) : l'état des images, les preuves et les blocages.
- [Checklist de déploiement](kubernetes-deployment-checklist.md) : les gates avant un premier déploiement.
- [Contrats entre services](interservice-contracts.md) : PHP, Next.js, Dash, API, MySQL.
- [Plan de tests d'intégration](integration-test-plan.md) : ce que prouvent les tests isolés.
- [Premier démarrage de MySQL](mysql-first-start.md) et [runbook Backend/MySQL](backend-mysql-validation-runbook.md) :
  procédures de validation isolée, écrites pour Docker Desktop et jamais exécutées ici.
- [Passation et comparaison locale](passation-et-comparaison-locale.md) : ce qui a été comparé au dépôt local.

Les constats datés (Docker Desktop, Windows, mémoire libre) sont ceux de l'époque et ne sont pas rejoués.

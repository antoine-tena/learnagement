# learnagement#T-203 · La carte publique de mobilité et le Gantt s'affichent juste
- **Type**: bug
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/web/`, `app/api/access_control/` ; migration non ; contrat d'API à décider
- **Origin**: vu en faisant learnagement#T-107

- `/dashboard/mobility-map_open`, liée depuis l'accueil public, est vide sans connexion : `api.php`
  répond 401.
- Le Gantt des modules affiche des jours au lieu des mois, avec l'ancienne bibliothèque aussi.

- [ ] Carte : reproduire, puis établir dans l'historique si elle devait être publique. Si oui,
      n'ouvrir que les universités, sans place, vœu ni donnée d'étudiant
- [ ] Gantt : reproduire, puis rétablir l'échelle en mois

## Files
- `app/web/index.php` : source of truth de la route publique
- `app/web/scripts/dependance_module/gantt.js` : edit

## Done when
La carte publique montre les universités sans connexion, ou son lien a disparu ; le Gantt est en mois.

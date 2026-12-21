# learnagement#T-132 · Créer et modifier un rendu
- **Type**: idea
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/api/domains/lnm_rendu_module.py`, `app/web/views/dashboard/deliverables/teacher/` ; migration à décider ; contrat d'API oui
- **Origin**: relecture des routes, 2026-12-21 : aucun moyen d'écrire un rendu

Étudiants et enseignants voient les rendus, mais aucune route ne les crée. Un rendu n'a qu'une date,
sans heure.

## Pistes, à choisir ou à remplacer

- [ ] L'enseignant responsable crée, déplace, annule ; les étudiants concernés sont prévenus
      (learnagement#T-130)
- [ ] Afficher à l'enseignant ce que la promo a déjà cette semaine-là (learnagement#T-133)
- [ ] Heure limite, lien de dépôt : utile, ou déjà fait par Moodle ?

## Files

- `app/api/domains/lnm_rendu_module.py` — edit
- `app/web/views/dashboard/deliverables/teacher/view.php` — edit

## Done when

Un enseignant crée un rendu pour son module et reçoit 403 pour celui d'un autre.

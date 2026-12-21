# learnagement#T-122 · Décider ce que « promo » veut dire
- **Type**: task
- **Priority**: 🟡 normal
- **Status**: to verify — accord de Flavien sur l'issue 15
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `docs/glossary.md`, `docs/adr/` ; migration non ; contrat d'API non
- **Origin**: https://github.com/FlavienVernier/learnagement/issues/15

`LNM_promo` désigne une année d'étude (IDU 4, sans année scolaire), pas une promotion qui garde son nom
jusqu'au diplôme. Notre glossaire le traduisait par `cohort`, soit le contresens signalé.
learnagement#T-91 renommerait la table avec ce mauvais mot.

## Pistes, à choisir ou à remplacer

- [x] Deux notions sont-elles utiles : la classe de l'année, et la promotion diplômée ? Oui :
      `program_year` et `graduating_cohort` ([ADR 0020](../../adr/0020-promo-classe-et-promotion.md))
- [x] La seconde sert aux statistiques, aux redoublants et à learnagement#T-145
- [ ] Répondre sur l'issue, ouverte depuis juin : le texte est prêt à la fin de l'ADR, à envoyer
      avec l'accord de l'utilisateur

## Files

- `docs/glossary.md` — edit

## Done when

Une décision écrite, acceptée par Flavien, avant tout renommage de table.

# learnagement#T-91 · Après Postgres : un schéma par domaine, noms du glossaire
- **Type**: idea
- **Priority**: ⚪ background
- **Status**: blocked — waiting for learnagement#T-39
- **Opened**: 2026-12-11
- **Effort**: L · **Owner**: — · **Due**: —
- **Origin**: réunion avec Flavien Vernier, 2026-11-17 ; sorti de learnagement#T-39 (migration à l'identique d'abord)

Ranger les tables dans un schéma par domaine et les renommer d'après `docs/glossary.md`, une fois
PostgreSQL en service. Ce que MRDBF a laissé, les vues `ExplicitSecondaryKs_*`, dépend des noms de
tables : la liste de ce qui casse est dans `docs/mrdbf.md`.

## « Promo » devient `program_year`

Décidé dans l'[ADR 0020](../../adr/0020-promo-classe-et-promotion.md) (learnagement#T-122), à faire
en une fois, après l'accord de Flavien :

- [ ] `LNM_promo`, `id_promo` (UE, étudiants, groupes, universités),
      `LNM_universite_as_promo`, leurs clés `FK_*_promo` et les triggers, MySQL et PostgreSQL
- [ ] La vue `ExplicitSecondaryKs_LNM_promo` et ses requêtes dans l'API et le lien CAS
- [ ] Interface publiée, à annoncer au README : route `/promos`, champs `id_promo` et `promo`,
      variable `CAS_ETUDIANTS_2_PROMO`
- [ ] `launcher/fake_data/` : `PublicCohort`, `cohort_id`, `COHORT_GROUP_TYPE`, `Student.cohort`
- [ ] `app/web/locales/` : la clé `cohort` et ses textes (« Cohort » en anglais, « Promotion » en
      français), et les libellés « promotion » de Dash et des routes de rendus et d'import

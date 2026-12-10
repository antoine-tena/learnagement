# learnagement#T-82 · Chez Flavien : une PR qui ne fait que déplacer les fichiers
- **Type**: task
- **Priority**: 🟠 important
- **Status**: blocked — waiting for Flavien (réponse au mail du 2026-12-11)
- **Opened**: 2026-12-10
- **Effort**: L · **Owner**: @antoine-tena · **Due**: — · **Session**: claude opus low
- **Touches**: dépôt de Flavien, `dev` (tous les chemins) ; migration non ; contrat d'API non
- **Origin**: mail à Flavien du 2026-12-11 ; remplace « tout en une fois » (2026-12-09)

Première étape pour que la structure du fork remplace celle de `dev`, s'il l'accepte : déplacer,
sans rien changer au comportement. Le moment est le sien. Sans cela, ses fichiers et les nôtres
divergent : un essai de fusion du 2026-12-10 donnait 135 conflits.

- [ ] Branche depuis `origin/dev` à jour, à ses noms (`refactor/…`, `docs/git.md`)
- [ ] Les déplacements de `docs/moved.md`, par `git mv` ; seuls les chemins changent dans le
      contenu ; pas de découpage de fichiers
- [ ] Notice : anciens et nouveaux chemins, ce qui change sur le serveur, retour arrière
- [ ] Texte de la PR soumis à l'utilisateur avant ouverture

## Tests attendus
| Cas | Attendu |
|---|---|
| Suite de tests avant et après | mêmes tests, mêmes résultats |
| `git diff -M` de la branche | des renommages et des lignes de chemins, rien d'autre |
| Instance lancée depuis la branche, base existante | toutes les applications répondent, données intactes |
| Commandes du lanceur et variables d'environnement | mêmes noms |

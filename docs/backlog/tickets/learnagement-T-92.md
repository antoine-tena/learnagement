# learnagement#T-92 · La CI complète tourne une fois sur le fork
- **Type**: task
- **Priority**: 🟡 normal
- **Status**: blocked — en attente de la révocation d'une clé de 2023 (`gitleaks`) et de la réparation de l'E2E (learnagement#T-70, T-78, T-79) ; `OSV-Scanner` réglé le 2026-12-21
- **Opened**: 2026-12-11
- **Effort**: S · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet medium
- **Touches**: `.github/workflows/ci.yml` ; migration non ; contrat d'API non
- **Origin**: mail à Flavien du 2026-12-11 ; au 2026-12-10, `ci.yml` n'avait aucune exécution

La CI complète ne part que d'une branche `release/**` : elle n'a jamais tourné.

- [x] La lancer sans publier de version (déclenchement à la main via `workflow_dispatch`), après learnagement#T-90
- [ ] Corriger chaque rouge ; ce qui vient d'ion-repo se corrige là-bas

## Exécution sur le fork (`antoine-tena`), 2026-12-21
- Dernier run : https://github.com/antoine-tena/learnagement/actions/runs/50891794871
- Réglés : `backend / python` et `assistant / python` (nom d'artefact corrigé dans ion-repo, `707c859`, épinglé dans `ci.yml`), `api-contract / contract` (`frontend: lab/javascript/nextjs`, `generate: ""` : « false » s'exécutait comme commande et échouait), `charter / charter` (l'ancien épinglage ignorait la règle `stack-versions`). Aucune release d'ion-repo nécessaire : les workflows sont cités par sha.

## Blocages restants (accord de l'utilisateur ou autre ticket)
1. **`secrets-scan / gitleaks`** : reste une détection de 2023, à traiter après révocation par son
   propriétaire (Flavien averti le 2026-12-21). Aucune exclusion
   accordée pour elle.
2. **`e2e (local)` et `e2e (domain)`** : `learnagement_backend_python_prod` et `learnagement_glitchtip_prod` ne démarrent pas (`failed to start`) ; relève de learnagement#T-70, T-78 et T-79.

## `OSV-Scanner (Cargo)`, réglé le 2026-12-21
`chrono` et `chrono-tz` (`RUSTSEC-2026-0543` et `0555`, abandonnées) sont remplacées par `jiff` 1.1.1 dans `app/importers/`, sans dérogation ; `osv-scanner` ne détecte plus rien sur `Cargo.lock`. La lecture des dates est dans `rust/dates.rs`, leur comportement figé par `tests/test_ical_dates.py`. Comparé à `chrono` sur 93 547 cas, seuls changent : l'heure d'été appliquée à partir de 2100, la seconde 60 lue comme 59, les années négatives ou au-delà de 9999 (et le 9999-12-31) refusées. Pas encore vérifié par un run de `ci.yml`.

L'image de l'importeur suit maintenant ce `Cargo.lock` : elle le copie, et `locked = true` (`[tool.maturin]`) fait échouer la construction quand il ne suit plus `Cargo.toml`. Vu en passant, non corrigé : dans `ci.yml`, `cargo test` et `cargo clippy` passent avant, sans `--locked`, et réécriraient un `Cargo.lock` en retard.

## `gitleaks`, exclusions ajoutées le 2026-12-21
`.gitleaksignore` : 9 empreintes exactes, accordées par l'utilisateur. 7 sont la clé d'exemple du
README public de `php-jwt`, 2 des valeurs de test.

## Done when
Une exécution verte de `ci.yml` sur `antoine-tena`.

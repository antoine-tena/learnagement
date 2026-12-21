# learnagement#T-106 · La politique de sécurité du contenu bloque vraiment
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `app/web/container/`, `app/web/views/`, `app/web/scripts/` ; migration non ; contrat d'API non
- **Origin**: relecture du code, 2026-12-21 ; suite de learnagement#T-69

L'en-tête CSP est en `Report-Only` et autorise `unsafe-inline` : il ne bloque rien, et personne ne
reçoit ses rapports.

## Pistes, à choisir ou à remplacer

- [ ] Recevoir les rapports (GlitchTip le permet-il ?) pendant deux semaines, puis bloquer
- [ ] Sortir le JavaScript des pages, ou un nonce par requête
- [ ] Les `onclick` écrits dans le HTML des vœux sont à reprendre
- [ ] Attendre learnagement#T-107, qui réduit la liste des hôtes à presque rien

## Files

- `app/web/container/apache.conf` — edit
- `app/web/container/ssl.conf` — edit, la même valeur en double
- `app/web/tests/apache-security-headers.test.mjs` — test

## Done when

`Content-Security-Policy` sans `Report-Only` ni `unsafe-inline` pour les scripts, et le parcours de
toutes les pages sans violation.

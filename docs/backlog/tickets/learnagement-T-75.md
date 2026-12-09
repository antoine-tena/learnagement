# learnagement#T-75 · Pages APC : les données en préversion, l'assistant coupé en production
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-10
- **Effort**: S · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet medium
- **Touches**: `app/dashboards/apc_dash/` (`apc_hub.py`, `apc20_chatbot_backend.py`), `deploy/env.*` ; migration non ; contrat d'API non
- **Origin**: réponse de Flavien du 2026-12-09 (point 10 : il attend la proposition du groupe IDU 5 sur l'IA) ; learnagement#T-61

Flavien ne dit pas quoi faire des pages APC d'ici là. Les onglets de données lisent l'API ; deux
onglets appellent un modèle de langue : le chatbot envoie les questions à Groq
(`api.groq.com`, hors de l'université, sans file ni plafond de coût, contre [AI-FEATURES]), et
« Assistant orientation » lit les PDF. Décidé (plein pouvoir) : garder ce qui lit des données,
couper ce qui envoie du texte dehors, jusqu'au service IA (learnagement#T-64).

- [ ] `APC_ASSISTANT_ENABLED` (`false` dans `env.prod`, `true` dans `env.dev`) : faux, les onglets
      chatbot et « Assistant orientation » disparaissent du hub, et `apc20_chatbot_backend.py`
      refuse d'appeler Groq
- [ ] Les autres onglets portent un bandeau « Préversion » (texte en français), le hub inchangé
      pour le reste
- [ ] `GROQ_API_KEY` déclarée dans `deploy/env.skeleton`, vide par défaut, jamais en prod
- [ ] `app/dashboards/apc_dash/README.md` : la colonne « en production » ; README

## Tests attendus
| Cas | Attendu |
|---|---|
| `APC_ASSISTANT_ENABLED=false`, hub étudiant | ni chatbot ni « Assistant orientation » dans les onglets |
| Même réglage, appel direct de la fonction du chatbot | aucune requête HTTP, message d'indisponibilité |
| `APC_ASSISTANT_ENABLED=true` | les onglets comme aujourd'hui |

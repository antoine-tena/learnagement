# learnagement#T-165 · Interroger Learnagement depuis un assistant
- **Type**: idea
- **Priority**: ⚪ background
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `lab/` ou `app/assistant/`, `app/api/` ; migration non ; contrat d'API non
- **Origin**: idée, 2026-12-21, à partir du jeton de lecture (learnagement#T-42)

« Combien d'heures de TP en IDU 4 ? » L'API sait répondre. Un petit serveur MCP donnerait ces
réponses aux assistants que les enseignants et les étudiants utilisent déjà.

## Pistes, à choisir ou à remplacer

- [ ] D'abord les 16 routes publiques de maquettes, rien de personnel
- [ ] Ensuite, avec le compte de la personne ? Les données partiraient chez un fournisseur : au DPO
      de le dire
- [ ] Un bon sujet pour l'équipe IA (learnagement#T-119)

## Files

- `docs/adr/0001-acces-externe-jeton-service.md` — source of truth des limites

## Done when

Cinq questions sur les maquettes reçoivent la bonne réponse, et une question sur un étudiant est
refusée.

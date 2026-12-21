# learnagement#T-187 · Voir et télécharger ses propres données
- **Type**: idea
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `app/api/domains/`, `app/web/views/dashboard/people/profile/` ; migration non ; contrat d'API oui
- **Origin**: idée, 2026-12-21, suite de learnagement#T-73

L'export d'une personne existe, mais seulement par une commande sur le serveur : Flavien devra
traiter chaque demande.

## Pistes, à choisir ou à remplacer

- [ ] Un bouton dans le profil, limité à soi, une fois par jour
- [ ] Lisible par un humain, et aussi par une machine
- [ ] La demande d'effacement reste humaine : une note ne s'efface pas sur demande
- [ ] Les données sur soi écrites par d'autres : au DPO de dire

## Files

- `launcher/personal_data.py` — source of truth du contenu
- `app/web/views/dashboard/people/profile/view.php` — edit

## Done when

Un étudiant fictif télécharge exactement ce que donne la commande, et jamais les données d'un autre.

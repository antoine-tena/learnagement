# Exemple PHP vanilla

Page complète et commentée : lit le jeton court `X-Project-Token` transmis par Traefik,
appelle `GET /etudiants/{id_etudiant}/absences` sur l'API Learnagement et affiche le résultat
en HTML échappé.

Lancer en local :

```bash
php -S 0.0.0.0:8000 index.php
```

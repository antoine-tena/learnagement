# 0001 · Accès externe en lecture seule par jeton de service

- **Statut** : acceptée
- **Date** : 2026-12-10
- **Ticket** : `learnagement#T-42`

## Contexte

Des projets de recherche voisins (visualisation des maquettes et des compétences) ont besoin de
consommer les données de maquettes et de modules de Learnagement. L'API n'est joignable que
depuis le réseau / VPN de l'université.

Deux approches étaient possibles :
1. Faire tourner les projets tiers dans le même environnement Docker Compose que Learnagement.
2. Garder les projets tiers à l'extérieur et exposer un accès API en lecture seule, authentifié
   par un jeton de service dédié.

## Décision

Les projets tiers restent hors de l'environnement Learnagement et appellent l'API de l'extérieur
via un **jeton de service en lecture seule** (`READONLY_SERVICE_TOKEN`, transmis en
`Authorization: Bearer <jeton>`).

Ce jeton :
- est restreint aux routes `GET` du domaine maquettes et modules (`domains/maquette_module/`) ;
- reçoit un refus `403 Forbidden` sur toute autre route (étudiants, enseignants, mobilité,
  stages, administration…) et sur toute méthode d'écriture (`POST`, `PATCH`, `PUT`, `DELETE`) ;
- reçoit `401 Unauthorized` s'il est absent ou invalide ;
- s'appuie sur le schéma OpenAPI (`app/api/openapi.json`) comme contrat stable.

## Coûts et compromis

- Un secret supplémentaire (`READONLY_SERVICE_TOKEN`) doit être configuré et tourné dans `.env`
  lorsque l'accès externe est activé (désactivé par défaut si la variable est absente ou vide).
- Les projets consommateurs doivent disposer d'un accès réseau vers l'API (VPN universitaire).
- Toute évolution des routes `GET` de maquettes et modules doit préserver la compatibilité du
  contrat OpenAPI.

## Options écartées

- **Déployer les projets tiers dans le même environnement** : couple le cycle de vie, les
  dépendances et la surface d'attaque des projets de recherche à la stack de production de
  Learnagement, et donne potentiellement accès au réseau interne (base MySQL, secrets partagés).
- **Ouvrir les routes en anonyme** : exposerait le détail des maquettes, séquençages et
  intervenants sans authentification ni possibilité de révocation par jeton.

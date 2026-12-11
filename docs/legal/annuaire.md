# Fiche de traitement — Annuaire des étudiants (`GET /etudiants`)

Document de synthèse à destination du **Délégué à la protection des données (DPO)** de l'Université Savoie Mont Blanc (USMB), décrivant le traitement mis en œuvre par l'annuaire interne des étudiants dans **Learnagement**.

## Responsable de traitement

Université Savoie Mont Blanc (USMB) — composante Polytech Annecy-Chambéry.

## Finalité du traitement

Mettre à disposition des membres authentifiés de la plateforme un **annuaire interne des étudiants** permettant d'identifier un étudiant par sa formation et sa promotion, et de le contacter via son adresse électronique institutionnelle dans le cadre des échanges pédagogiques et administratifs.

## Base légale

Le traitement est fondé sur l'**exécution d'une mission d'intérêt public** dont est investie l'université (article 6, paragraphe 1, point e du RGPD — mission de service public de l'enseignement supérieur).

## Champs affichés (minimisation)

Conformément au principe de minimisation des données (article 5.1.c du RGPD), `GET /etudiants` ne renvoie que les **cinq champs** strictement nécessaires à l'annuaire :

- **Nom** (`nom`)
- **Prénom** (`prenom`)
- **Formation** (`formation`)
- **Promotion** (`promo`)
- **Adresse électronique institutionnelle** (`mail`)

Aucune recherche ou filtrage sur des champs hors de cette liste n'est exposé par l'annuaire.

Les autres données relatives à l'étudiant (date de naissance, adresse électronique personnelle, numéro de téléphone, adresse postale, absences, stages, évaluations) sont **exclues de l'annuaire** et ne sont accessibles que via des routes dédiées vérifiant un droit explicite sur l'étudiant (l'étudiant lui-même, le responsable des études ou l'enseignant responsable sur son périmètre).

## Destinataires des données

L'annuaire est réservé aux **utilisateurs connectés** de Learnagement (étudiants, enseignants et personnels administratifs disposant d'un compte actif). Tout accès non authentifié est refusé (`401 Unauthorized`).

Les données ne font l'objet d'**aucun transfert en dehors de l'Union européenne**.

## Durée de conservation

Les données de l'annuaire sont conservées pendant la **durée d'inscription de l'étudiant** à l'établissement. Les modalités techniques d'archivage et de suppression après la sortie de l'établissement sont suivies dans le ticket `learnagement#T-73`.

## Droits des personnes

Conformément au RGPD, chaque étudiant dispose des droits suivants sur ses données :

- Droit d'**accès**
- Droit de **rectification**
- Droit d'**effacement**
- Droit à la **limitation du traitement**
- Droit d'**opposition** (pour des raisons tenant à sa situation particulière)

Ces droits s'exercent auprès du **Délégué à la protection des données (DPO)** de l'USMB. En cas de difficulté persistante, la personne concernée peut adresser une **réclamation à la CNIL** ([cnil.fr](https://www.cnil.fr)).

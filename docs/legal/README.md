# Les données personnelles et les pages légales

Les fiches de ce dossier sont la source des pages publiques du web. Une règle qui change ici change
aussi la page, dans le même commit.

| Page du web | Vue | Source |
|---|---|---|
| `/mentions-legales` | `app/web/views/legal/notice.php` | réglages `LEGAL_*` du `.env` |
| `/confidentialite` | `app/web/views/legal/privacy.php` | [annuaire](annuaire.md), [mobilité](mobility.md), [conservation](conservation.md), et ce que fait le code |
| `/accessibilite` | `app/web/views/legal/accessibility.php` | learnagement#T-152 |

Les textes, en français et en anglais, sont dans `app/web/locales/`, section `legal`. Les pages
s'ouvrent sans connexion, depuis le bas de chaque écran du web et des tableaux de bord.

## À remplir par l'établissement

Dans le `.env` de l'instance, puis relancer. Une ligne vide affiche « À compléter par
l'établissement » sur la page. Une adresse mail seule devient un lien.

| Variable | Ce qu'elle contient |
|---|---|
| `LEGAL_PUBLISHER` | l'éditeur du site : nom, adresse, téléphone |
| `LEGAL_PUBLICATION_DIRECTOR` | le directeur ou la directrice de la publication |
| `LEGAL_HOSTING_PROVIDER` | l'hébergeur : nom, adresse, téléphone |
| `LEGAL_CONTACT` | le contact du site, aussi pour l'accessibilité |
| `LEGAL_DPO_CONTACT` | comment joindre le délégué à la protection des données |

`DATA_RETENTION_DAYS` est lue par la purge et par la page : elles disent la même durée.

## À valider par le délégué à la protection des données

- [ ] Learnagement est inscrit au registre des traitements de l'université.
- [ ] Le responsable de traitement et la base légale : la mission d'intérêt public est écrite pour
      l'annuaire et la mobilité seulement ; il manque les notes, les absences, les rendus, les
      stages, l'agenda et les données du personnel.
- [ ] La durée : 365 jours après la fin des études, et qui inscrit la date de fin
      ([conservation](conservation.md)).
- [ ] Ce qui reste après l'anonymisation, et si cela suffit à ne plus reconnaître quelqu'un.
- [ ] Les sauvegardes, gardées un an environ.
- [ ] La durée des journaux techniques (adresse IP, page, navigateur) : rien ne les efface
      aujourd'hui.
- [ ] Les services qui reçoivent l'adresse IP du visiteur : OpenStreetMap, Google Maps (avec une
      clé), et pour les tableaux de bord jsDelivr, Font Awesome et placehold.co.
- [ ] Les cookies : tous sont nécessaires au fonctionnement ou au choix de la langue, donc sans
      bandeau de consentement.
- [ ] Le texte des trois pages.

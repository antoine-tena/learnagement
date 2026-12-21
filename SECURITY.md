# Signaler une faille de sécurité

> [!IMPORTANT]
> **Proposition, à valider par Flavien Vernier** (learnagement#T-183). Le canal, les règles et la
> suite donnée ne l'engagent pas encore. Aucun délai de réponse n'est promis pour l'instant.

N'ouvrez pas d'issue, de pull request ni de discussion publique qui décrive une faille : elle
serait visible de tous avant d'être corrigée.

## Comment signaler

Par le signalement privé de GitHub, sur le dépôt de référence :
[signaler une faille](https://github.com/FlavienVernier/learnagement/security/advisories/new)
(onglet « Security », bouton « Report a vulnerability »). Seuls les responsables du dépôt le
lisent.

Ce canal doit encore être activé sur le dépôt. S'il n'apparaît pas, ouvrez une
[issue](https://github.com/FlavienVernier/learnagement/issues) qui demande seulement un contact
privé, sans aucun détail sur la faille.

## Ce qu'il faut dire

- la version ou le commit essayé, et l'environnement (`dev`, `prod` en local…) ;
- les étapes qui reproduisent le problème, avec des données fictives ;
- ce qu'un attaquant pourrait en faire.

Ne joignez **aucune donnée personnelle** : ni nom, ni adresse mail, ni note, ni identifiant réel,
ni jeton, ni mot de passe, ni capture d'écran qui en montre. Décrivez la donnée atteinte (« les
notes d'un autre étudiant ») sans la copier.

## Ce qui est permis

- **Oui** : chercher des failles sur **votre propre instance**, installée sur votre machine, avec
  le jeu de données fictif.
- **Non** : tester la **production**, ou toute instance qui n'est pas la vôtre, même « pour
  vérifier » : ni balayage, ni essai de mot de passe, ni accès à un compte ou à des données
  d'autrui.

Si vous tombez sur une faille de la production en l'utilisant normalement, arrêtez-vous là, ne
gardez rien de ce que vous avez vu et signalez-la.

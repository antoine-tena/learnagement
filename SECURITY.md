# Signaler une faille de sécurité

N'ouvrez pas d'issue, de pull request ni de discussion publique qui décrive une faille : elle
serait visible de tous avant d'être corrigée.

## Comment signaler

Par le signalement privé de GitHub :
[signaler une faille](https://github.com/antoine-tena/learnagement/security/advisories/new)
(onglet « Security », bouton « Report a vulnerability »). Seuls les responsables du dépôt le
lisent. La réponse vient dès que possible, sans délai garanti.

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

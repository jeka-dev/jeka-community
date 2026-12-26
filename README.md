# jeka-community

Suivi de popularité, veille et brouillons de posts pour [JeKa](https://jeka.dev). Dépôt privé.

## Trafic GitHub

GitHub ne garde que 14 jours de trafic. L'action `save-traffic` le sauvegarde chaque jour dans `data/` :

- `traffic.csv` : vues et clones par jour (jours terminés uniquement)
- `referrers.csv` : provenance des visiteurs, en total glissant sur 14 jours à la date du relevé
- `pages.csv` : les 10 pages du dépôt les plus vues, en total glissant sur 14 jours à la date du relevé
- `stars.csv` : stars et forks à la date du relevé

### Mise en place

1. Créer un token GitHub *fine-grained* : propriétaire `jeka-dev`, accès limité au dépôt `jeka`, permission **Administration : Read-only**.
2. L'ajouter dans ce dépôt : Settings > Secrets and variables > Actions, sous le nom `JEKA_TRAFFIC_TOKEN`.
3. Lancer l'action une fois à la main depuis l'onglet Actions pour vérifier.

Quand le token expire, l'action échoue : il faut le renouveler et mettre le secret à jour.

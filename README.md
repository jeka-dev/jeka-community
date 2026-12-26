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

## Visites de jeka.dev et de la documentation

La même action lit [GoatCounter](https://jeka.goatcounter.com), qui compte les visites du site et de la doc (chemins en `/jeka/`) :

- `site-pages.csv` : visiteurs par jour et par page (jours terminés uniquement)
- `site-referrers.csv` : provenance des visiteurs, par jour

### Mise en place

1. Dans GoatCounter, avec le compte support@jeka.dev : menu du nom d'utilisateur > API, créer une clé qui peut seulement lire les statistiques.
2. L'ajouter dans ce dépôt comme secret, sous le nom `GOATCOUNTER_TOKEN`.

Sans ce secret, l'action ignore cette partie et sauvegarde seulement le trafic GitHub.

## Proposition de la semaine

Chaque lundi matin, l'action `weekly-proposal` lance l'agent `growth-lead` (`.claude/agents/growth-lead.md`). Il lit les
chiffres, cherche qui parle de JeKa, et ouvre une issue avec **une seule action** à faire et sa preuve. Il ne publie rien : il
n'a ni terminal, ni token GitHub.

- Fermer l'issue comme *completed* (fait) ou *not planned* (refusé), avec un commentaire si besoin : l'agent en tient compte.
- Tant que ce dépôt est public, l'issue ne montre pas le brouillon du post.

### Mise en place

L'action utilise la clé `ANTHROPIC_API_KEY` partagée par l'organisation. Premier passage, le 26 décembre 2026 : environ 0,12 dollar.

Les deux secrets possibles :

- `CLAUDE_CODE_OAUTH_TOKEN` : utilise l'abonnement Claude. Lancer `claude setup-token` dans un terminal pour l'obtenir. Prioritaire s'il est présent.
- `ANTHROPIC_API_KEY` : clé de la console Anthropic, facturée à l'usage. Dépense plafonnée à 2 dollars par passage.

Sans secret, l'action ne fait rien.

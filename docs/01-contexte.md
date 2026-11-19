# Contexte et objectifs

## L'entreprise

*Schaffter Pives* est une PME de production industrielle de pives de qualité répartie sur trois sites :

| Site | Départements |
|---|---|
| Lausanne (siège) | Direction, Ressources Humaines, Exploitation (Informatique, Facilities), Finances & Compta, Marketing |
| Reconvilier (usine) | Production, Service clientèle de Reconvilier |
| Yverdon-les-Bains | Recherche & Développement, Service clientèle d'Yverdon |

L'organigramme compte un PDG, un comité de direction et huit départements (Marketing, Exploitation, Service clientèle, Ressources Humaines, Finances & Compta, Production, Recherche & Développement), soit environ 340 collaborateurs et 120 ordinateurs, 20 imprimantes MFP et 3 étiqueteuses.

## Mandat

En tant que responsable informatique nouvellement engagé, je dois prouver en 8 semaines qu'un outil libre de gestion de parc et de helpdesk répond aux besoins de l'entreprise. L'entreprise a imposé **GLPI** et la connexion à l'annuaire du serveur LIN1 (**SRV-LIN1-01**) ; le serveur GLPI s'appelle **SRV-GSI-01**.

## Objectifs du POC (cahier des charges)

| Objectif | Exigences |
|---|---|
| 1. Installation | SRV-GSI-01, GLPI, sécurisation, extension LDAP de PHP, annuaire LDAP de LIN1 ajouté depuis l'interface web, sauvegarde dès l'installation terminée |
| 2. Entités | Structure hiérarchique **par département** (un chef de département voit les actifs de son département), quelques bureaux (lieux), choix des CI |
| 3. Inventaire | Saisie manuelle d'éléments réseau, agent GLPI sur une machine Linux et une machine Windows, activation des agents |
| 4. SNMP | Agent en service, modules activés depuis l'interface, plages IP, tâches de découverte, import des machines découvertes, tâches d'exploration SNMP |
| 5. Helpdesk | Validation de la solution en 48 h, gabarits par défaut, catégories, SLA et règles |

L'évaluation (semaine 8) suit un déroulé précis : connexions refusées des comptes par défaut, aucune alerte de sécurité, lien GLPI ↔ LDAP, deux agents qui remontent, tâches SNMP, puis un scénario de tickets avec cinq comptes LDAP (user1, user2, informaticien, helpdesker, responsable) et le contrôle des périodes de fermeture du calendrier. Ce scénario a été joué intégralement (chapitre 12).

## Démarche

Toute l'infrastructure est **reproductible** : les VM s'installent sans intervention (preseed Debian, `autounattend.xml` Windows), l'annuaire est décrit en LDIF, GLPI est installé et configuré par scripts (`bin/console`, API REST). Les étapes demandées « dans l'interface web » ont été réellement faites dans l'interface (navigateur piloté par Playwright) et capturées. Chaque étape est décrite dans ce rapport **telle qu'on la fait à la main dans GLPI**. Les sources sont dans le dépôt (`infra/`, `ldap/`, `glpi/`), le journal de bord dans `JOURNAL.md`.

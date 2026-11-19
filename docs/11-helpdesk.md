# Helpdesk

## Groupes de techniciens

*Administration > Groupes* : `Support N1` (kevin.morel) et `Support N2 – Infrastructure` (resp.info, kevin.morel), cochés « Peut être assigné » et « Peut être notifié ». Les **responsables** des groupes de département LDAP (ex. claire.dubois pour `g-marketing`) sont marqués *Responsable* dans l'onglet *Utilisateurs* du groupe : ils valident les demandes de leur équipe.

![Groupes](images/helpdesk-01-groupes.png)

## Calendrier et périodes de fermeture

*Configuration > Intitulés > Calendriers* : **Horaires Schaffter Pives**, lundi à vendredi 07:30–12:00 et 13:00–17:30. *Configuration > Intitulés > Périodes de fermeture* (jours fériés vaudois), liées au calendrier :

| Période | Dates |
|---|---|
| **Nouvel-an** | 1er–2 janvier (récurrent) |
| **Pâques** | vendredi saint → lundi de Pâques (2026 et 2027) |
| Ascension | 14.05.2026, 06.05.2027 |
| Lundi de Pentecôte | 25.05.2026, 17.05.2027 |
| Fête nationale | 1er août (récurrent) |
| Lundi du Jeûne fédéral | 21.09.2026, 20.09.2027 |
| **Noël** | 25 décembre (récurrent) |

![Périodes de fermeture](images/poc-tickets-17-periodes-fermeture.png)
![Calendrier](images/helpdesk-calendrier.png)

## Catégories de tickets

*Configuration > Intitulés > Catégories ITIL* :

| Catégorie | Incident | Demande | Entité (visibilité) |
|---|---|---|---|
| Matériel › Poste de travail | ✓ | ✓ | toutes |
| Matériel › Imprimante / Étiqueteuse | ✓ | | toutes |
| Matériel › Demande de nouveau matériel | | ✓ | toutes |
| Logiciel › Installation | | ✓ | toutes |
| Logiciel › Problème / Bug | ✓ | | toutes |
| Réseau › Accès réseau, VPN / Wi-Fi | ✓ | ✓ | toutes |
| **Gestion des accès informatiques** › Mot de passe, Nouveau compte / Droits | ✓ (mot de passe) | ✓ | toutes |
| **Assistance informatique pour la production** | ✓ | | **Production** uniquement |
| **Maintenance des serveurs** | ✓ | | **Informatique** uniquement |

Les deux dernières sont créées dans leur entité (non récursives) : un employé du Marketing ne les voit pas.

![Catégories](images/helpdesk-02-categories.png)

## Gabarits par défaut et formulaires

**GLPI 12** : les utilisateurs Self-Service créent leurs tickets par le **catalogue de services**, avec deux formulaires livrés : *Signaler un incident* (crée un incident) et *Demander un service* (crée une demande). *Administration > Formulaires* : dans chacun, les questions **Catégorie**, **Titre** et **Description** sont **obligatoires**, et la liste des catégories est filtrée sur le type (incident / demande).

![Formulaire Demander un service (éditeur)](images/helpdesk-10-formulaire-demande-editeur.png)

Pour les tickets saisis par les techniciens (interface standard) : *Assistance > Gabarits* – **Gabarit Incident** et **Gabarit Demande** : champs obligatoires *Catégorie*, *Titre*, *Description* ; valeur prédéfinie *Urgence = Moyenne* ; *Impact* masqué. Définis comme gabarit par défaut sur l'**entité racine** (*Administration > Entités > Schaffter Pives > Assistance*, hérité par les sous-entités) et sur chaque catégorie (gabarit incident / demande).

![Gabarit Incident - champs obligatoires](images/helpdesk-03b-gabarit-incident-obligatoires.png)

Profil **Self-Service** épuré (*Administration > Profils > Self-Service*) : réservations et FAQ retirées ; l'utilisateur n'a que *Accueil*, *Catalogue de services* et *Tickets* (les siens).

## SLA

*Configuration > Niveaux de services > Ajouter* : **Contrat de service Schaffter Pives**, calendrier « Horaires Schaffter Pives ». Onglet *SLA* :

| SLA | Prise en charge (TTO) | Résolution (TTR) | Utilisé pour |
|---|---|---|---|
| Standard | 4 h | 16 h ouvrées | par défaut |
| Production | 1 h | 8 h ouvrées | tickets de l'entité Production |
| Urgent | 30 min | 4 h ouvrées | priorité Très haute ou Majeure |

**Escalade** (onglet *Escalade* de chaque SLA de résolution) : à **75 %** du délai (exécution 25 % avant l'échéance : −4 h, −2 h, −1 h), action *Groupe de techniciens* → ajout de `Support N2 – Infrastructure`. Actions automatiques `slaticket` et `closeticket` actives.

![SLA](images/helpdesk-05b-sla.png)
![Escalade](images/helpdesk-06-escalade-standard.png)

## Règles métier pour les tickets

*Administration > Règles > Règles métier pour les tickets*, appliquées à la création, dans cet ordre :

| # | Critères | Actions |
|---|---|---|
| 0 | Type = incident OU demande | Groupe demandeur = groupe par défaut de l'utilisateur |
| 1 | Catégorie = *Assistance informatique pour la production* | **Priorité = Majeure** ; SLA Urgent |
| 2 | Priorité = Très haute OU Majeure | SLA **Urgent** |
| 3 | Entité = Production ET priorité ≠ Très haute/Majeure ET catégorie ≠ assistance production | SLA **Production** |
| 4 | Entité ≠ Production ET priorité ≠ Très haute/Majeure | SLA **Standard** |
| 5 | Catégorie sous *Réseau* OU sous *Gestion des accès informatiques* OU = *Maintenance des serveurs* | Groupe attribué **Support N2 – Infrastructure** |
| 6 | Toutes les autres catégories | Groupe attribué **Support N1** |
| 7 | Catégorie sous *Gestion des accès informatiques* ET type = demande | **Demande de validation au responsable du groupe du demandeur** |

Les critères des règles 1 à 4 et 5–6 sont mutuellement exclusifs : chaque ticket reçoit exactement un SLA et un groupe, ce qui revient à « arrêter si correspond » sans empêcher les règles suivantes (groupe, validation) de s'appliquer.

![Règles métier](images/helpdesk-07-regles-metier.png)
![Règle de validation](images/helpdesk-08-regle-validation.png)

Le responsable voit la demande dans le bloc **« Vos tickets à valider »** de sa page d'accueil (son profil par défaut est *Observer*, qui a le droit de valider) et l'approuve ou la refuse dans le ticket.

## Validation de la solution en 48 h

*Administration > Entités > Schaffter Pives > Assistance* : **Fermeture automatique des tickets résolus après 2 jours**, hérité par toutes les entités. Quand un technicien résout un ticket, le demandeur a 48 h pour **approuver** (ticket clos) ou **refuser** (ticket rouvert) la solution ; sans réponse, l'action automatique `closeticket` ferme le ticket.

![Entité racine - Assistance](images/helpdesk-04-entite-racine-assistance.png)

## Notifications

Le labo n'a pas de serveur de messagerie : les notifications par e-mail de GLPI sont paramétrables (*Configuration > Notifications*) mais **ne sont pas envoyées** dans le POC. Les utilisateurs suivent leurs tickets et validations dans l'interface.

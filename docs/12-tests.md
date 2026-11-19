# Tests du helpdesk

Tous les tests ont été faits avec les **vrais comptes LDAP** (interface web pilotée par Playwright, captures automatiques), le 19.11.2026.

## Scénario de l'évaluation (POC)

| N° | Scénario | Compte | Résultat attendu | Résultat obtenu | Capture |
|---|---|---|---|---|---|
| P1 | Accueil du Self-Service | julien.favre (user1) | Accès uniquement à la création/au suivi de ses tickets | Menu : Accueil, Catalogue de services, Tickets | `poc-tickets-01` |
| P2 | Formulaire vide | julien.favre | Catégorie, titre, description obligatoires | « Ce champ est requis » ×3 | `poc-tickets-02` |
| P3 | Catégories proposées | julien.favre | Pas « Assistance informatique pour la production » ni « Maintenance des serveurs » | Absentes | `poc-tickets-03` |
| P4 | Demande d'accès à un programme, « Gestion des accès informatiques » | julien.favre | Ticket créé, validation demandée au responsable | Ticket 4, Support N2, SLA Standard, validation pour claire.dubois | `poc-tickets-04` |
| P5 | Incident « Assistance informatique pour la production » | luca.ferrari (user2) | Priorité maximale | Ticket 5 : priorité **Majeure**, SLA Urgent, Support N1 | `poc-tickets-05` |
| P6 | Incident « Maintenance des serveurs » | nicolas.jeanneret (informaticien) | Ticket créé | Ticket 6 : Support N2, SLA Standard | `poc-tickets-06` |
| P7 | Page d'accueil du responsable | claire.dubois | La demande d'accès y figure, validation possible | « Vos tickets à valider : ID 4 » ; **Approuver** → validation acceptée | `poc-tickets-10` à `12` |
| P8 | Liste du helpdesker | kevin.morel | Les 3 tickets | 3 tickets | `poc-tickets-13` |
| P9 | Ticket de production : priorité, résolution | kevin.morel | Priorité au maximum, ticket résolu | Majeure ; statut *Résolu* | `poc-tickets-14` |
| P10 | Ticket de gestion des accès : résolution | kevin.morel | Ticket résolu | statut *Résolu* | `poc-tickets-15` |
| P11 | Périodes de fermeture | admin | Pâques, Noël, Nouvel-an | Présentes | `poc-tickets-17` |

![Demande à valider sur l'accueil du responsable](images/poc-tickets-10-responsable-accueil-a-valider.png)
![Liste du helpdesker](images/poc-tickets-13-helpdesker-liste.png)

## Tests complémentaires

| N° | Scénario | Compte | Résultat attendu | Résultat obtenu | Capture |
|---|---|---|---|---|---|
| T1 | Employé de Production : incident Matériel › Poste de travail | luca.ferrari | Support N1 + SLA Production | Ticket 7 : Support N1, SLA Production | `test-t1` |
| T2 | Employée RH : demande Gestion des accès › Mot de passe | celine.monnier | Support N2 + SLA Standard | Ticket 8 : Support N2, SLA Standard (+ validation par anne.berset) | `test-t2` |
| T3 | Ticket en priorité Majeure dans l'entité Production | helpdesk | SLA Urgent quelle que soit l'entité | Ticket 9 : SLA Urgent (et non Production) | `test-t3` |
| T4 | Ticket sans catégorie / titre | julien.favre | Refusé | Refusé (P2) | `poc-tickets-02` |
| T5 | Solution proposée, le demandeur **refuse** | julien.favre | Ticket rouvert | Ticket 4 repasse *En cours* avec le motif du refus | `test-t5` |
| T6 | Solution proposée, le demandeur **ne répond pas** | — | Fermeture automatique | Ticket 5 *Clos* par `closeticket` | `test-t6` |
| T7 | Ticket qui dépasse 75 % de son TTR | — | Ajout du groupe Support N2 | Ticket 7 : Support N1 + **Support N2** | `test-t7` |
| T8 | Visibilité | claire.dubois / julien.favre | Directrice : tickets et actifs du Marketing ; employé : ses tickets | Conforme | `test-t8` |
| T9 | Connexion LDAP par profil | julien, claire, kevin, resp.info | Self-Service / Observer / Technician / Super-Admin | Conforme | `ldap-17`, `habilitations-03` |

**Méthode pour T6 et T7** (sans attendre 48 h ni plusieurs heures ouvrées) : script `glpi/tests/13_tests_helpdesk_serveur.sh` sur SRV-GSI-01 :

```
# T6 : on recule la date de résolution de 3 jours, puis on lance l'action automatique
UPDATE glpi_tickets SET solvedate = NOW() - INTERVAL 3 DAY WHERE id = 5;
php front/cron.php closeticket          # → « Production : 1 », ticket 5 statut 6 (clos)
# T7 : on avance l'échéance du niveau d'escalade (calculé sur le calendrier : 20.11 09:00)
UPDATE glpi_slalevels_tickets SET date = NOW() - INTERVAL 1 MINUTE WHERE tickets_id = 7;
php front/cron.php slaticket            # → groupes attribués : Support N1, Support N2 – Infrastructure
```

Le délai de fermeture reste à 2 jours dans la configuration : seule la date du ticket de test a été modifiée.

![Solution refusée : ticket rouvert](images/test-t5-b-solution-refusee-ticket-rouvert.png)
![Escalade : groupe N2 ajouté](images/test-t7-escalade-groupe-n2-a.png)

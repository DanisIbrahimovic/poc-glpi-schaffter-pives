# POC GLPI – Schaffter Pives

**Module GSI – CPNV, ES Ingénierie des systèmes**
Danis Ibrahimovic et *binôme (à compléter)* – novembre 2026

Ce wiki documente la preuve de concept (POC) d'un système de gestion de parc et de helpdesk **GLPI 12.0.2** pour la PME fictive *Schaffter Pives* : installation sécurisée, annuaire LDAP, entités par département, inventaire par agents et par SNMP, helpdesk avec SLA et règles. Le même contenu est rendu en PDF sur Moodle.

## Page de garde : connexions

!!! warning "Aucun mot de passe sur ce wiki public"
    La sécurité de l'installation fait partie de l'évaluation. Les mots de passe du labo figurent uniquement dans **l'annexe « Connexions » du PDF rendu sur Moodle**.

### Machines du labo (réseau 10.10.10.0/24, domaine `schaffter.lan`)

| Machine | IP | Rôle | OS | Accès |
|---|---|---|---|---|
| **SRV-GSI-01** | 10.10.10.20 | Serveur GLPI 12.0.2 + plugin GLPI Inventory 1.7.0 + agent de scan SNMP | Debian 13.7 « trixie » (sans GUI) | Web : <https://srv-gsi-01.schaffter.lan/> (HTTP → HTTPS) · SSH : `danis@10.10.10.20` |
| **SRV-LIN1-01** | 10.10.10.11 | Annuaire OpenLDAP (recrée le serveur LDAP de LIN1) | Debian 13.7 (sans GUI) | LDAP : `ldap://srv-lin1-01.schaffter.lan:389` + StartTLS obligatoire · SSH par clé |
| deb-client-01 | 10.10.10.31 | Poste de test Linux avec GLPI Agent (tag *Production*) | Debian 13.7 (sans GUI) | SSH par clé |
| win-client-01 | 10.10.10.41 | Poste de test Windows avec GLPI Agent (tag *Finances*) | Windows 11 Professionnel 23H2 | Console VMware, compte local `danis` |
| snmp-printer-01 | 10.10.10.51 | Imprimante réseau **simulée** (Brother HL-5370DW rejouée par snmpsim) | Debian 13.7 (sans GUI) | SNMP v2c (communauté privée) · SSH par clé |
| RT-LAB-NAT-01 | 10.10.10.2 | Passerelle NAT / DNS du labo (VMware VMnet8) | — | — |

### Comptes

| Usage | Compte | Source |
|---|---|---|
| Système (SSH + sudo) sur les serveurs | `danis` | Local Linux (root verrouillé) |
| Super-admin GLPI nominatif | `dibrahimovic` | Base interne GLPI |
| Compte de secours GLPI | `glpi` | Base interne GLPI |
| POC – user1 (employé hors production) | `julien.favre` | LDAP (Marketing, Self-Service) |
| POC – user2 (employé de la production) | `luca.ferrari` | LDAP (Production, Self-Service) |
| POC – informaticien (non helpdesker) | `nicolas.jeanneret` | LDAP (Informatique, Self-Service) |
| POC – helpdesker | `kevin.morel` | LDAP (Technician) |
| POC – responsable | `claire.dubois` | LDAP (directrice Marketing, Observer) |
| Responsable informatique | `resp.info` | LDAP (Super-Admin) |

Sur la page de connexion GLPI, choisir la **source de connexion** : « SRV-LIN1-01 - OpenLDAP Schaffter Pives » pour les comptes LDAP, « Base interne GLPI » pour `dibrahimovic` / `glpi`.

## Plan du rapport

1. [Contexte et objectifs](01-contexte.md)
2. [Architecture](02-architecture.md)
3. [Choix techniques](03-choix-techniques.md)
4. [Installation (LDAP, GLPI, sauvegarde initiale)](04-installation.md)
5. [Sécurité](05-securite.md)
6. [Connexion LDAP et habilitations](06-ldap.md)
7. [Structure : entités, lieux, bureaux](07-structure.md)
8. [Saisie manuelle des CI](08-saisie-ci.md)
9. [Agents Linux et Windows](09-agents.md)
10. [Découverte et inventaire SNMP](10-snmp.md)
11. [Helpdesk](11-helpdesk.md)
12. [Tests du helpdesk](12-tests.md)
13. [Mises à jour et sauvegardes](13-maintenance.md)
14. [Problèmes rencontrés et solutions](14-problemes.md)
15. [Conclusion](15-conclusion.md)

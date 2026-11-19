# Checklist finale (cahier des charges et énoncés)

Rapport : `rendu/Rapport-POC-GLPI-Schaffter-Pives.pdf` (chapitres = n° du wiki) · Wiki : https://danisibrahimovic.github.io/poc-glpi-schaffter-pives/

## Exigences techniques

| Exigence | Fait | Où (système) | Documenté |
|---|---|---|---|
| Libre choix de l'OS | ✅ | Debian 13.7 | ch. 3 |
| GLPI | ✅ | GLPI 12.0.2 sur SRV-GSI-01 | ch. 3, 4 |
| Nom du serveur SRV-GSI-01 | ✅ | hostname `srv-gsi-01` | ch. 2 |
| Sécurisation de l'installation | ✅ | HTTPS, données hors web, comptes, ufw, SSH… | ch. 5 |
| Extension LDAP de PHP | ✅ | `php8.4-ldap` | ch. 4, 6 |
| LDAP de LIN1 recréé (SRV-LIN1-01) | ✅ | OpenLDAP, StartTLS | ch. 3, 4 |
| Annuaire ajouté depuis l'interface web | ✅ | Configuration > Authentification | ch. 6 |
| Sauvegarde BDD + documents dès l'installation | ✅ | `/var/backups/glpi/*-0901.*` + snapshot | ch. 4 |
| Structure hiérarchique (organigramme) | ✅ | 13 entités | ch. 7 |
| Organisation par département, chef = visibilité de son département | ✅ | règles d'habilitation LDAP | ch. 6 |
| Quelques bureaux | ✅ | 20 lieux | ch. 7 |
| Choix des CI | ✅ | | ch. 3 |
| Saisie manuelle d'éléments réseau (PC, imprimante…) | ✅ | 7 CI + PC ↔ switch | ch. 8 |
| Agent sur machine Linux | ✅ | deb-client-01 (+ srv-gsi-01) | ch. 9 |
| Agent sur machine Windows | ✅ | win-client-01 (MSI silencieux) | ch. 9 |
| Activation des agents | ✅ | Administration > Inventaire | ch. 9 |
| SNMP : agent en service | ✅ | srv-gsi-01 | ch. 10 |
| SNMP : modules activés depuis l'interface | ✅ | Modules des agents | ch. 10 |
| SNMP : plages IP | ✅ | 10.10.10.1-254 | ch. 10 |
| SNMP : tâches de découverte | ✅ | « Découverte réseau - LAN labo » | ch. 10 |
| SNMP : import des machines découvertes | ✅ | règle + conversion d'actif non géré | ch. 10 |
| SNMP : tâches d'exploration SNMP | ✅ | « Inventaire réseau SNMP » | ch. 10 |
| Helpdesk : validation de la solution en 48 h | ✅ | fermeture auto 2 jours | ch. 11, 12 (T5, T6) |
| Helpdesk : gabarits par défaut | ✅ | gabarits + formulaires | ch. 11 |
| Helpdesk : catégories de tickets | ✅ | 15 catégories | ch. 11 |
| Helpdesk : SLA et règles | ✅ | 3 SLA + escalade, 8 règles | ch. 11, 12 |

## Contenu du rapport

| Élément demandé | Où |
|---|---|
| Titre, table des matières | PDF p. 1–2 |
| Documentation technique, choix techniques | ch. 2–13 / ch. 3 |
| Choix de l'OS | ch. 3 |
| Connexion au LDAP du LIN1 | ch. 4, 6 |
| Étapes de création et problèmes rencontrés | ch. 4–11, 14 |
| Choix des CI | ch. 3 |
| Étapes d'installation et d'activation des agents | ch. 9 |
| Machines de test et leur OS | ch. 2 (+ ch. 9) |
| Configuration de la découverte SNMP | ch. 10 |
| Configuration de la gestion des tickets | ch. 11 |
| Création des règles et des SLA | ch. 11 |
| Tests de la gestion des tickets | ch. 12 |
| Système et planification des mises à jour | ch. 13 |
| Conclusion et problèmes rencontrés | ch. 14, 15 |
| Wiki : lien accessible de l'extérieur | GitHub Pages |
| Wiki : page de garde avec toutes les connexions | page d'accueil (sans mots de passe) ; annexe du PDF avec mots de passe |

## Déroulé du POC (contexte/poc-deroulement-evaluation.txt)

| Point | Prêt | Preuve |
|---|---|---|
| Fiche : OS, compte Linux + IP, comptes GLPI admin, 5 comptes LDAP, URL | ✅ | annexe PDF, `secrets/CONNEXIONS-PRIVE.md` |
| SSH avec IP + mot de passe | ✅ | ch. 5 |
| glpi/tech/normal/post-only refusés | ✅ | ch. 5 |
| Pas d'erreur de sécurité, lien LDAP | ✅ | ch. 5, 6 |
| 2 agents qui remontent | ✅ | ch. 9 |
| Tâche SNMP (cible, agent, données) et tâche de découverte | ✅ | ch. 10 |
| Scénario des tickets (user1, user2, informaticien, responsable, helpdesker) | ✅ | ch. 12 |
| Périodes de fermeture Pâques, Noël, Nouvel-an | ✅ | ch. 11 |

## Reste à faire de mon côté
- Compléter le nom du binôme (page de titre : `infra/doc/build-pdf.py`, wiki : `docs/index.md`) puis régénérer le PDF.
- Relire le rapport.

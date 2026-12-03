# Guide POC – semaine 8 (antisèche)

Mots de passe : `secrets/CONNEXIONS-PRIVE.md` (et annexe du PDF). URL : <https://srv-gsi-01.schaffter.lan/> (depuis le poste hôte : ajouter `10.10.10.20 srv-gsi-01.schaffter.lan` au fichier `hosts` et importer `infra/pki/ca.crt` dans les autorités de confiance, ou accepter l'avertissement du navigateur).

## Avant l'évaluation (J-1)

1. Démarrer les 5 VM dans VMware (VMnet8 en 10.10.10.0/24). Si besoin, revenir au snapshot **`05-poc-pret`** (VM éteinte → *Snapshot Manager* → *Go To*).
2. Vérifier :
   ```
   ssh danis@10.10.10.20                         # mot de passe du compte Linux
   systemctl is-active apache2 mariadb php8.4-fpm glpi-agent cron
   ssh -i ~/.ssh/poc-glpi_ed25519 danis@10.10.10.11 systemctl is-active slapd
   ```
3. Répétition automatique de tout le déroulé : `python -I glpi/tests/repetition-poc.py` (40 contrôles OK/ÉCHEC, tickets de répétition purgés à la fin, captures + `bilan.md` dans `rendu/repetition-<date>/`). Dernier passage : 03.12.2026, 40/40.
4. Forcer un inventaire sur les clients pour avoir un « dernier contact » récent (voir plus bas).
5. Supprimer les tickets de test si on veut une liste vide (*Assistance > Tickets* → tout cocher → *Actions > Supprimer définitivement*), ou les garder comme exemples.

## Déroulé de l'évaluation (contexte/poc-deroulement-evaluation.txt)

### Console
- `ssh danis@10.10.10.20` avec le mot de passe (autorisé pour ce compte uniquement ; root interdit). `sudo -i` pour root.

### Interface web
| Demande | Où / comment |
|---|---|
| `glpi/glpi`, `tech/tech`, `normal/normal`, `post-only/postonly` ne marchent pas | Page de login, source **« Base interne GLPI »** → « Identifiant ou mot de passe incorrect » |
| Connexion admin | `dibrahimovic`, source **Base interne GLPI** (pas l'annuaire !) |
| Pas d'erreur de sécurité | Page d'accueil sans bandeau d'alerte ; *Configuration > Générale > Système* : prérequis OK |
| Lien GLPI ↔ LDAP | *Configuration > Authentification > Annuaires LDAP > SRV-LIN1-01… > onglet **Tester*** (5 étapes vertes) ; onglets *Informations avancées* (TLS = Oui), *Groupes* (memberof) |

### Agents
| Demande | Où / comment |
|---|---|
| 2 agents (Windows + Linux) | *Administration > Inventaire > Agents* : WIN-CLIENT-01 (tag Finances), deb-client-01 (tag Production) + srv-gsi-01 (agent de scan) |
| Remonter les 2 agents | Liste des agents → clic sur l'**élément lié** (ordinateur) → bloc *Agent* de la fiche ordinateur → petite icône à droite de **« Demander un inventaire »** (GLPI contacte l'agent sur le port 62354, réponse « Demandé à hh:mm ») → recharger : *Dernière mise à jour de l'inventaire* change. « Statut de l'agent » (icône voisine) affiche `waiting` |
| Tâche SNMP avec cible, agent, données | *Administration > GLPI Inventory > Tâches > Gestion des tâches* → « Inventaire réseau SNMP - équipements importés » → *Configuration du job* (cible = imprimante, acteur = srv-gsi-01) → *Exécutions des jobs* ; résultat : *Parc > Imprimantes > PRN-RCV-PROD-01* (compteur 7792 pages, toner, n° de série) |
| Tâche de découverte qui découvre | Même menu → « Découverte réseau - LAN labo » (cible plage `LAN labo 10.10.10.0/24`) → *Exécutions des jobs* « Inventorié 4 / Créé 4 » ; *GLPI Inventory > Réseau > État des découvertes* |
| Relancer une tâche | Fiche de la tâche → *Actions* → **Forcer le démarrage**, puis forcer l'inventaire de l'agent srv-gsi-01 (ou `sudo glpi-agent --force` sur srv-gsi-01) |

### Gestion des tickets (comptes LDAP, source « SRV-LIN1-01 - OpenLDAP Schaffter Pives »)
| Étape | Compte | Quoi faire / montrer |
|---|---|---|
| user1 | `julien.favre` | Menu limité à Accueil / Catalogue / Tickets. *Accueil > Demander un service* : liste des catégories **sans** « Assistance informatique pour la production » ni « Maintenance des serveurs » ; *Envoyer* à vide → catégorie, titre, description « Ce champ est requis ». Créer : catégorie **Gestion des accès informatiques**, titre « Accès au programme X » |
| user2 | `luca.ferrari` | *Signaler un incident*, catégorie **Assistance informatique pour la production** |
| informaticien | `nicolas.jeanneret` | *Signaler un incident*, catégorie **Maintenance des serveurs** |
| responsable | `claire.dubois` | Accueil (profil Observer) : bloc **« Vos tickets à valider »** → ouvrir le ticket → commentaire → **Approuver** |
| helpdesker | `kevin.morel` | *Assistance > Tickets* : les 3 tickets. Ticket production : priorité **Majeure** (max), SLA Urgent. Résoudre : *Répondre ▾ > Ajouter une solution* → *Ajouter*. Idem pour la demande d'accès |
| admin | `dibrahimovic` | *Configuration > Intitulés > Périodes de fermeture* : **Pâques**, **Noël**, **Nouvel-an** (+ calendrier « Horaires Schaffter Pives ») |

## Refaire à la main (si on me le demande)

| Tâche | Chemin |
|---|---|
| Créer une entité | *Administration > Entités > Ajouter* : nom, « Comme enfant de » |
| Créer un lieu / bureau | *Configuration > Intitulés > Lieux > Ajouter* : nom, lieu parent, entité racine + récursif |
| Saisir un CI | *Parc > Ordinateurs > Ajouter* → gabarit « Poste de travail Schaffter Pives » (n° SP-#### auto) → onglet *Gestion* pour l'achat/garantie |
| Relier un PC à un port de switch | Fiche du switch > *Ports réseau* > port > *Connecté à* (ou fiche du PC > port > connecter) |
| Importer un utilisateur LDAP | *Administration > Utilisateurs > Liaison annuaire LDAP > Importation de nouveaux utilisateurs > Rechercher* → cocher → *Actions > Importer* |
| Ajouter un annuaire LDAP | *Configuration > Authentification > Annuaires LDAP > Ajouter* (voir chapitre 6 du rapport) |
| Règle d'habilitation | *Administration > Règles > Règles d'affectation d'habilitations* → *Ajouter* : critère *Groupe* ; actions *Entité*, *Profil*, *Récursif* |
| Ajouter une plage IP | *GLPI Inventory > Réseau > Plages IP > Ajouter* puis onglet *Identifiants SNMP associés* |
| Lancer une découverte | *GLPI Inventory > Tâches > Ajouter* → job *Découverte réseau* → cible plage IP, acteur agent srv-gsi-01 → tâche active → *Forcer le démarrage* |
| Importer un actif découvert | *Parc > Actifs non gérés* → cocher → *Actions > Convertir* → type |
| Créer une catégorie | *Configuration > Intitulés > Catégories ITIL > Ajouter* (incident/demande, visible interface simplifiée, entité) |
| Créer un SLA | *Configuration > Niveaux de services > Contrat de service Schaffter Pives > onglet SLA > Ajouter* (type TTO/TTR, durée) ; escalade : fiche SLA > *Escalade* |
| Créer une règle ticket | *Administration > Règles > Règles métier pour les tickets > Ajouter* (critères, actions, ordre par glisser-déposer) |
| Gabarit | *Assistance > Gabarits* → champs obligatoires / prédéfinis / masqués ; défaut : *Entités > Assistance* |
| Fermeture auto 48 h | *Administration > Entités > Schaffter Pives > Assistance* : « Fermeture automatique des tickets résolus après » = 2 jours |
| Formulaire du catalogue | *Administration > Formulaires* → question → « Obligatoire » |

## Commandes utiles

```
# Agents : forcer un inventaire
sudo glpi-agent --force                                  # Linux (srv-gsi-01, deb-client-01)
"C:\Program Files\GLPI-Agent\glpi-agent.bat" --force     # Windows (cmd administrateur)
systemctl status glpi-agent                              # / Services Windows « GLPI Agent »

# LDAP depuis srv-gsi-01 (StartTLS + compte de service)
ldapsearch -ZZ -H ldap://srv-lin1-01.schaffter.lan -D cn=glpi-bind,ou=services,dc=schaffter,dc=lan -W \
  -b ou=users,dc=schaffter,dc=lan "(uid=julien.favre)" memberOf

# GLPI (en www-data)
sudo -u www-data php /var/www/glpi/bin/console ldap:synchronize_users
sudo -u www-data php /var/www/glpi/bin/console system:check_requirements
sudo -u www-data php /var/www/glpi/front/cron.php taskscheduler      # prépare les tâches GLPI Inventory

# SNMP (imprimante simulée)
snmpget -v2c -c <communauté> 10.10.10.51 1.3.6.1.2.1.1.5.0 1.3.6.1.2.1.43.10.2.1.4.1.1

# Sauvegarde / restauration
sudo /usr/local/sbin/glpi-backup.sh ; ls -lh /var/backups/glpi
sudo /usr/local/sbin/glpi-restore-test.sh
```

## En cas de problème

| Symptôme | Solution |
|---|---|
| Admin « session expirée » / refusé | Source de connexion = **Base interne GLPI** |
| Un compte LDAP n'a pas le bon profil | Menu utilisateur en haut à droite → changer de profil / d'entité ; sinon `ldap:synchronize_users` |
| La tâche SNMP ne démarre pas | `cron.php taskscheduler` puis `glpi-agent --force` sur srv-gsi-01 |
| SSH ne répond plus après un snapshot pris VM allumée | Redémarrer la VM |
| Tout casser | Revenir au snapshot `05-poc-pret` (ou `04-inventaire-ok`, `03-glpi-installe`) |

Snapshots : `01-installation-de-base` (toutes), `02-ldap-ok` (srv-lin1-01), `03-glpi-installe` et `03b-ldap-connecte` (srv-gsi-01), `04-inventaire-ok` (toutes), `05-poc-pret` (toutes, VM éteintes).

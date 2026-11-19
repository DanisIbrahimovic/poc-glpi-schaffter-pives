# POC GLPI – Schaffter Pives

Ce dossier contient tout ce qu'il faut pour réaliser le POC GLPI du module GSI (CPNV, ES ingénierie des systèmes), du début à la fin : infrastructure, installation, configuration, tests, rapport PDF et wiki.

Je suis Danis, étudiant. Je joue le rôle du responsable informatique de la PME fictive **Schaffter Pives**. Le travail est noté sur deux choses :
1. Un **rapport** (PDF + wiki accessible depuis l'extérieur du réseau du CPNV).
2. Un **POC en semaine 8** : l'enseignant me donne une liste de tâches à exécuter ou à afficher en direct sur mon installation. Je dois donc **comprendre et savoir refaire** chaque étape dans l'interface GLPI, pas seulement avoir une installation qui marche.

## Fichiers fournis

| Fichier | Contenu |
|---|---|
| `contexte/cahier-des-charges.txt` | L'énoncé complet du projet : exigences techniques, contenu du rapport, objectif « Entités ». **C'est la référence. Tout ce qui y est demandé doit être fait et documenté.** |
| `contexte/organigramme.png` | Organigramme de l'entreprise = la structure hiérarchique à reproduire en entités GLPI. Il donne aussi le parc par département. |
| `contexte/sites.png` | Répartition des départements sur les 3 sites (Lausanne, Reconvilier, Yverdon-les-Bains). |
| `contexte/poc-deroulement-evaluation.txt` | **Déroulé exact de l'évaluation POC de la semaine 8.** Prioritaire sur le reste de ce fichier en cas de conflit : voir la section « Exigences du POC » ci-dessous. |
| `contexte/objectif-4-snmp.txt` | Énoncé de l'objectif 4 (SNMP) : agent en service, modules, plages IP, tâches de découverte, import, tâches d'exploration. Rapport : étapes de configuration de l'agent pour la découverte SNMP + machines de test et leur OS. |
| `contexte/snmp-rappel-fonctionnement.txt`, `contexte/snmp-structure-oid.png` | Rappel théorique SNMP (UDP 161/162, traps, MIB, OID) à reprendre dans le chapitre SNMP du rapport. |
| `contexte/objectif-3-inventaire-agents.txt` | Énoncé de l'objectif 3 (inventaire) : saisie manuelle, agents Linux/Windows. Le rapport doit aussi indiquer **les étapes de l'activation des agents** (côté GLPI : activation de l'inventaire, agent visible dans la liste, premier inventaire forcé, contrôle du résultat). |

Lis les trois avant de commencer.

## Exigences du POC (contexte/poc-deroulement-evaluation.txt) – prioritaires

L'enseignant suivra ce déroulé. Tout ce qui suit doit marcher tel quel le jour J, et `GUIDE-POC.md` le reprend pas à pas.

**Fiche à fournir avant le POC** (annexe PDF + `secrets/CONNEXIONS-PRIVE.md`) : OS utilisé, compte Linux + mot de passe + IP du serveur, compte admin GLPI, comptes LDAP ci-dessous, URL de l'interface web GLPI.

**Comptes LDAP de démonstration** (rôles imposés) :

| Rôle POC | Compte | Pourquoi |
|---|---|---|
| user1 – employé lambda hors production | `julien.favre` (Marketing) | Self-Service, entité Marketing |
| user2 – employé lambda de la production | `luca.ferrari` (Production) | Self-Service, entité Production |
| informaticien non helpdesker | `nicolas.jeanneret` (Informatique, **pas** dans `g-techniciens`) | Self-Service, entité Informatique |
| helpdesker | `kevin.morel` (`g-techniciens`) | Technicien, voit tous les tickets |
| responsable | `claire.dubois` (directrice Marketing, responsable de user1) | Valide la demande d'accès de user1 |

**Console** : SSH sur srv-gsi-01 avec l'IP et le mot de passe du compte Linux. ⇒ Exception à « SSH par clé uniquement » : sur **srv-gsi-01**, l'authentification SSH par mot de passe est autorisée pour le compte d'administration uniquement (`Match User`), root toujours interdit ; documenter ce compromis dans le chapitre Sécurité.

**Comptes par défaut** : `glpi/glpi`, `tech/tech`, `normal/normal`, `post-only/postonly` doivent tous échouer. Après connexion admin, **aucun avertissement de sécurité** sur la page d'accueil / Configuration → Général. Le lien GLPI ↔ LDAP doit être visible et testable.

**Agents** : Administration → Inventaire → Agents : exactement 2 agents (Windows et Linux) + l'agent de srv-gsi-01 (scans) ; pour chacun, forcer l'inventaire depuis la fiche de l'agent et vérifier la remontée. Tâches : une tâche d'**inventaire réseau SNMP** avec une cible (plage IP), un agent, et des données remontées ; une tâche de **découverte** qui fait des découvertes.

**Catégories de tickets imposées** (en plus de l'arborescence §7.2, « Comptes et accès » est renommée « Gestion des accès informatiques ») :
- `Gestion des accès informatiques` (entité racine, récursive, demandes) → **circuit de validation** : règle métier « Envoyer une demande de validation » au **responsable du groupe du demandeur** (superviseur du groupe GLPI importé du LDAP ; `claire.dubois` est responsable du groupe `g-marketing`). Le responsable voit la validation sur sa page d'accueil et l'approuve.
- `Assistance informatique pour la production` (créée dans l'entité **Production**, incidents) → invisible pour user1 ; règle : **priorité Majeure** (maximum) → donc SLA Urgent.
- `Maintenance des serveurs` (créée dans l'entité **Informatique**, incidents) → invisible pour user1, utilisable par l'informaticien.

**Gabarits** : champs obligatoires **catégorie, titre et description** (le lieu reste proposé mais facultatif). user1 (Self-Service) n'a accès qu'à la création/au suivi de ses tickets : profil Self-Service épuré (pas de réservations, FAQ en lecture seule au plus).

**Helpdesker** : voit les 3 tickets du scénario, résout le ticket de production (priorité au maximum) et celui de la gestion des accès.

**Calendrier** : périodes de fermeture nommées exactement `Pâques`, `Noël`, `Nouvel-an` (en plus des autres fériés vaudois).

## Point important : le LDAP n'existe plus

Le cahier des charges demande une connexion au LDAP du serveur de LIN1, **SRV-LIN1-01**. Ce serveur et son annuaire n'existent plus. Il faut donc **reconstruire SRV-LIN1-01 avec un annuaire OpenLDAP** (section 3), puis connecter GLPI dessus.

## Noms de serveurs imposés

- Serveur GLPI : **SRV-GSI-01** (imposé par l'énoncé). Hostname `srv-gsi-01`, FQDN `srv-gsi-01.schaffter.lan`.
- Serveur LDAP : **SRV-LIN1-01** (imposé par l'énoncé). Hostname `srv-lin1-01`, FQDN `srv-lin1-01.schaffter.lan`.

Ces noms doivent apparaître tels quels dans le rapport (en majuscules quand on parle du serveur, comme dans l'énoncé).

---

## 1. À vérifier au tout début

Avant de créer quoi que ce soit :

1. **Hyperviseur disponible sur cette machine.** Regarde ce qui est installé (libvirt/QEMU-KVM, VirtualBox…), si la virtualisation matérielle est active, et combien de RAM, de CPU et de disque sont libres. Le POC complet demande environ 9 Go de RAM pour les VM (voir section 2). Si c'est trop juste, réduis la taille de la VM Windows en premier.
2. **ISO Windows.** Cherche une ISO Windows 10/11 déjà présente (Téléchargements, dossiers ISO de l'hyperviseur). S'il n'y en a pas, **demande-moi** de télécharger l'ISO **Windows 11 Enterprise Evaluation** (90 jours gratuits, suffisant pour 8 semaines) depuis le Microsoft Evaluation Center, et attends-la. Prends Windows 10 si Windows 11 pose problème (TPM, Secure Boot), et note-le dans le journal.
3. **Compte GitHub.** Vérifie si `gh` est installé et connecté (`gh auth status`). Il faut un compte pour publier le wiki (section 9). Sinon, demande-moi de me connecter.
4. **Imprimante réseau réelle.** Demande-moi s'il y a une imprimante réseau avec SNMP accessible. Si non, on la simule (section 6).

Tant que tu attends mes réponses, avance sur tout ce qui n'en dépend pas.

## 2. Infrastructure à créer

Toutes les VM sont sur un **réseau virtuel isolé dédié** au POC, avec un accès NAT vers Internet pour les paquets.

| VM | Rôle | OS | IP | RAM / vCPU |
|---|---|---|---|---|
| `srv-lin1-01` | Annuaire OpenLDAP (remplace LIN1) | Debian stable, sans interface graphique | 10.10.10.11 | 1 Go / 1 |
| `srv-gsi-01` | Serveur GLPI + GLPI Agent pour la découverte SNMP | Debian stable, sans interface graphique | 10.10.10.20 | 3 Go / 2 |
| `deb-client-01` | Machine de test Linux, avec agent | Debian stable, sans interface graphique | 10.10.10.31 | 1 Go / 1 |
| `win-client-01` | Machine de test Windows, avec agent | Windows 11 (ou 10) | 10.10.10.41 | 4 Go / 2 |
| `snmp-printer-01` | Imprimante réseau (réelle ou simulée, section 6) | Debian minimal si simulée | 10.10.10.51 | 512 Mo / 1 |

- Réseau : `10.10.10.0/24`, passerelle et DNS fournis par l'hyperviseur (NAT).
- Domaine interne : **`schaffter.lan`**. Chaque VM a son nom en FQDN (`srv-gsi-01.schaffter.lan`, etc.). La résolution de noms passe par `/etc/hosts` sur chaque machine, ou par le DNS de l'hyperviseur s'il le permet.
- **Debian stable** : prends la version stable actuelle. Vérifie quelle version de PHP elle fournit et qu'elle est compatible avec la version de GLPI retenue (section 4).
- **Installation automatisée** : preseed ou cloud-init pour les Debian, `autounattend.xml` pour Windows. Garde tous les scripts et fichiers de config dans `infra/`, pour que tout puisse être recréé.
- **Snapshots** : un snapshot de chaque VM après l'installation de base, puis après chaque grande étape (LDAP OK, GLPI installé, inventaire OK, helpdesk OK). Nomme-les clairement. Ils servent aussi de filet de sécurité pour le POC.

## 3. SRV-LIN1-01 : annuaire OpenLDAP

- Installe `slapd` + `ldap-utils`. Base DN : **`dc=schaffter,dc=lan`**.
- Active l'overlay **`memberOf`**. GLPI s'en sert pour lire les groupes de chaque utilisateur.
- Crée un **compte de service en lecture seule** pour GLPI : `cn=glpi-bind,ou=services,dc=schaffter,dc=lan`, avec des ACL qui l'autorisent à lire `ou=users` et `ou=groups`, et rien d'autre.
- Active le chiffrement **StartTLS** avec un certificat auto-signé (CA du labo). GLPI doit se connecter en StartTLS. Si ça bloque après une vraie tentative, passe en LDAP simple, et note la raison et le problème dans le journal.
- Structure :
  - `ou=users`, `ou=groups`, `ou=services`
  - Groupes (`groupOfNames`), un par département/sous-département de l'organigramme :
    `g-direction`, `g-marketing`, `g-informatique`, `g-facilities`, `g-clientele-yverdon`, `g-clientele-reconvilier`, `g-rh`, `g-finances`, `g-production`, `g-rd`
  - Groupes transverses : `g-directeurs` (tous les directeurs et responsables), `g-techniciens` (le service informatique)
- Utilisateurs de test (`inetOrgPerson`) : au moins **un directeur ou responsable et un employé par département**, avec des noms réalistes (prénom.nom). Mets aussi le compte `resp.info` (moi, responsable informatique, dans `g-informatique` et `g-techniciens`) et un deuxième technicien.
- Tout passe par des fichiers **LDIF** versionnés dans `ldap/`. Un script doit pouvoir recréer l'annuaire entier.
- Vérifie avec `ldapsearch` depuis `srv-gsi-01` (connexion en StartTLS avec le compte glpi-bind).

## 4. SRV-GSI-01 : installation de GLPI

### Choix de version
- La découverte réseau et l'inventaire SNMP (« tâches », « modules ») passent par le **plugin GLPI Inventory** (`glpi-project/glpi-inventory-plugin`), le successeur de FusionInventory. L'inventaire agent de base est natif dans GLPI.
- **Prends la version de GLPI la plus récente qui est officiellement compatible avec la dernière version du plugin GLPI Inventory.** Vérifie-le sur les pages GitHub des releases des deux projets, avant d'installer. Note dans le journal les versions choisies et la raison.

### Installation
- Pile : **Apache + PHP-FPM + MariaDB** sur Debian, avec toutes les extensions PHP demandées par GLPI, **y compris l'extension LDAP de PHP (`php-ldap`)**, explicitement demandée par l'énoncé. Le rapport doit montrer son installation et sa présence (`php -m | grep ldap` + le contrôle de prérequis de GLPI). L'installation doit passer le contrôle de prérequis de GLPI **sans aucun avertissement**.
- Base de données : base `glpi` et utilisateur MariaDB dédié `glpi`, avec des droits limités à cette base. Exécute `mariadb-secure-installation` (ou l'équivalent). Charge les fuseaux horaires dans MariaDB et accorde le droit SELECT sur `mysql.time_zone_name` à l'utilisateur glpi (GLPI le demande).
- Installation en ligne de commande avec `bin/console` dès que c'est possible, pour que ce soit scriptable. Langue `fr_FR`, fuseau `Europe/Zurich`.
- Cron GLPI exécuté par le cron système (pas en mode « GLPI » sur les visites), toutes les minutes, sous l'utilisateur `www-data`.

### Sauvegarde juste après l'installation (demandée par l'énoncé)
- **Dès que l'installation est terminée** (GLPI installé et sécurisé, avant toute configuration), fais une sauvegarde de la **base de données** (`mysqldump` de la base `glpi`) **et des documents liés** (dossier `files` avec les documents GLPI, + `config`). Range-la dans `/var/backups/glpi/` sur SRV-GSI-01, avec la date dans le nom, et fais aussi un snapshot de la VM.
- Le rapport montre les commandes, la taille et l'emplacement des fichiers, et explique comment restaurer.

### Sécurité (le cahier des charges insiste dessus)
Tout ce qui suit doit être fait, puis documenté dans un chapitre « Sécurité » du rapport :
- Apache : le DocumentRoot pointe **uniquement sur `glpi/public`**, avec les règles de réécriture recommandées par la doc GLPI.
- Répertoires `config`, `files`, `marketplace` et logs **sortis de l'arborescence web**, conformément à la doc GLPI (fichier `inc/downstream.php` + `local_define.php`), avec les bons propriétaires et droits.
- **HTTPS** avec un certificat signé par la CA du labo (la même que pour le LDAP) et une redirection HTTP → HTTPS. En-têtes de sécurité de base. Cookies de session `secure` et `httponly`, `session.cookie_samesite`.
- Suppression de `install/install.php` après l'installation.
- Les **4 comptes par défaut** (`glpi`, `tech`, `normal`, `post-only`) : nouveaux mots de passe forts. Désactive `normal` et `post-only`. Crée un super-admin nominatif et garde `glpi` comme compte de secours.
- Pare-feu **ufw** : n'autorise que 22 (SSH), 80 et 443 entrants, plus ce dont l'agent a besoin.
- SSH : pas de connexion root, authentification par clé.
- Une politique de mots de passe pour les comptes locaux GLPI.
- Tous les mots de passe sont générés aléatoirement et stockés **uniquement** dans `secrets/CONNEXIONS-PRIVE.md`. Ce fichier est dans `.gitignore` et ne doit jamais être publié.

## 5. Configuration de GLPI

Automatise la configuration via l'**API REST de GLPI** (ou `bin/console` / scripts) quand c'est possible, et versionne tout dans `glpi/`. Mais **le rapport décrit chaque étape telle qu'on la fait dans l'interface web** (menus, onglets, champs), parce que je dois pouvoir la refaire à la main pendant le POC.

### 5.1 Connexion LDAP
L'énoncé demande d'**ajouter l'annuaire LDAP dans GLPI depuis l'interface web de SRV-GSI-01**. Fais-le donc **dans l'interface web** (avec Playwright si tu automatises), pas par l'API ni en base, et capture chaque écran : c'est la partie « déroulement de la connexion du LDAP » du rapport.
- Configuration → Authentification → Annuaires LDAP : serveur `srv-lin1-01.schaffter.lan`, StartTLS, base DN, compte glpi-bind, champ de login `uid`, mapping des champs (nom, prénom, email, téléphone).
- Recherche des groupes via l'attribut `memberOf` des utilisateurs.
- Importe les utilisateurs et les groupes LDAP. Teste la connexion avec un compte LDAP sur la page de login.
- Synchronisation automatique des utilisateurs LDAP (action automatique `ldapsync` ou commande `bin/console`), planifiée.

### 5.2 Entités (organisation PAR DÉPARTEMENT)
Renomme l'entité racine en **Schaffter Pives**, puis crée l'arborescence exacte de l'organigramme :

```
Schaffter Pives
├── Direction                (PDG + Comité de direction)
├── Marketing
├── Exploitation
│   ├── Informatique
│   └── Facilities
├── Service clientèle
│   ├── Clientèle Yverdon
│   └── Clientèle Reconvilier
├── Ressources Humaines
├── Finances & Compta
├── Production
└── Recherche & Développement
```

### 5.3 Habilitations (qui voit quoi)
Exigence de l'énoncé : un chef de département voit tous les actifs de son département. Mets-le en place avec des **règles d'affectation d'habilitations** basées sur les groupes LDAP :
- `g-techniciens` → profil **Technicien** sur `Schaffter Pives`, récursif. `resp.info` → **Super-Admin**, récursif.
- Chaque directeur ou responsable (`g-directeurs` + son groupe de département) → profil **Observer** sur l'entité de son département, récursif, + **Self-Service** pour ouvrir des tickets.
- Chaque employé (groupe de département) → **Self-Service** sur l'entité de son département.
- Les membres de `g-direction` → Observer sur `Schaffter Pives`, récursif.

Teste avec plusieurs comptes que la visibilité est bien limitée. Ces tests vont dans le rapport.

### 5.4 Lieux (géographie, séparée des entités)
Les entités = départements (budget, droits). Les lieux = l'endroit physique (pour le technicien). Crée les lieux dans l'entité racine, récursifs, pour qu'ils soient visibles partout :

```
Lausanne
└── Siège
    ├── Salle serveur 001
    ├── Bureau Informatique 101
    ├── Bureau Facilities 102
    ├── Bureau RH 201
    ├── Bureau Finances 202
    ├── Bureau Marketing 203
    └── Direction 301
Reconvilier
└── Usine
    ├── Atelier de production A
    ├── Atelier de production B
    ├── Bureau responsable production
    └── Service client R1
Yverdon-les-Bains
└── Bâtiment R&D
    ├── Laboratoire R&D 1
    ├── Bureau R&D 2
    └── Service client Y1
```

Choix à documenter : le Marketing n'apparaît sur aucun site dans `sites.png`. Je l'ai placé à **Lausanne** avec la direction.

### 5.5 Choix des CI
Le rapport doit justifier les CI retenus (définition ITIL dans le cahier des charges). Pour le POC on gère :
- **Ordinateurs** (PC fixes, laptops, Mac), **Imprimantes** (MFP et étiqueteuses, avec un type « Étiqueteuse »), **Matériels réseau** (switch, routeur), **Logiciels** et **licences**, **Utilisateurs** et **groupes** (venant du LDAP), et les **contrats/fournisseurs** liés au matériel saisi.
- Hors périmètre du POC (à justifier) : téléphones, écrans, périphériques, câbles, baies.
- Ce choix reprend notre travail précédent sur les informations à inventorier. Chaque CI a des infos **techniques** (modèle, n° de série, OS, IP), **administratives** (n° d'inventaire, entité, lieu, utilisateur, statut) et **financières** (date et prix d'achat, fournisseur, fin de garantie, amortissement).

Configure les intitulés nécessaires : types (PC fixe, Laptop, Mac, MFP, Étiqueteuse, Switch, Routeur), fabricants, statuts (En stock, En service, En réparation, Au rebut), fournisseur(s), et le **numéro d'inventaire automatique** (gabarit d'autonumérotation GLPI, par ex. `SP-<####>`).

### 5.6 Saisie manuelle d'éléments
Saisis à la main (via l'API pour la reproductibilité, mais documenté comme une saisie dans l'interface) au moins :
- `PC-RCV-PROD-001` : PC fixe, Production, Atelier A, avec infos financières complètes
- `LT-YVD-SCY-001` : laptop, Clientèle Yverdon, Service client Y1
- `MAC-LSN-MKT-001` : Mac, Marketing, Bureau Marketing 203
- `MFP-LSN-RH-01` : imprimante MFP, RH, Bureau RH 201
- `ETQ-YVD-RD-01` : étiqueteuse, R&D, Laboratoire R&D 1
- `SW-LSN-01` : switch, Informatique, Salle serveur 001, avec quelques ports réseau, et **au moins un ordinateur relié à un port du switch** (l'énoncé insiste sur ce lien via les lieux)

Convention de nommage : `TYPE-SITE-DEPT-NNN` (LSN = Lausanne, RCV = Reconvilier, YVD = Yverdon). À expliquer dans le rapport.

## 6. Agents et SNMP

### 6.1 Agents
- **deb-client-01** : installe GLPI Agent (paquet officiel, version alignée avec le serveur), configuré vers `https://srv-gsi-01.schaffter.lan/`, en **service systemd**. Il doit faire confiance à la CA du labo. Lance un premier inventaire et vérifie qu'il apparaît dans GLPI.
- **win-client-01** : installe GLPI Agent avec le MSI officiel, **en ligne de commande silencieuse** (comme un déploiement GPO), avec le serveur, le mode service et la CA en paramètres. Vérifie qu'il apparaît dans GLPI.
- Configure GLPI (Administration → Inventaire) pour l'import, et des **règles d'import/de liaison** qui placent automatiquement les machines dans la bonne entité (par exemple selon un tag d'agent : `TAG=Production`, etc.). Mets un tag différent sur chaque client de test et vérifie qu'ils arrivent dans la bonne entité.
- Rapport : les étapes d'installation sur chaque OS + la liste des machines de test avec leur OS (tableau).

### 6.2 Équipement SNMP
- Si j'ai une imprimante réelle : utilise-la et note son modèle et son IP.
- Sinon : `snmp-printer-01` simule une imprimante avec **snmpsim**, en rejouant un enregistrement SNMP d'une vraie imprimante, pour que GLPI la reconnaisse comme une imprimante (pas comme un simple serveur Linux). Si ce n'est pas possible, mets un `snmpd` configuré au mieux. **Le rapport doit dire clairement que c'est une simulation et pourquoi.**
- Communauté SNMP v2c non par défaut (pas `public`), limitée au réseau du labo. Mentionne SNMPv3 comme amélioration pour la production, dans le rapport.

### 6.3 Découverte et inventaire réseau (dans l'ordre de l'énoncé)
1. **GLPI Agent en tant que service** sur `srv-gsi-01` (c'est lui qui fait les scans), avec les modules de découverte et d'inventaire réseau.
2. **Activer les modules** dans l'interface du plugin GLPI Inventory (Network discovery, Network inventory) pour cet agent.
3. **Plage IP** : `10.10.10.0/24` (ou plus restreint), entité racine.
4. **Authentification SNMP** : la communauté choisie.
5. **Tâche de découverte** sur cette plage, exécutée par l'agent de srv-gsi-01.
6. **Importer** les machines découvertes dans l'inventaire (équipements non gérés → import), avec des règles d'import pour les placer correctement.
7. **Tâche d'exploration (inventaire) SNMP** sur les équipements importés. Vérifie que l'imprimante remonte ses infos (modèle, n° de série, compteurs si disponibles).

Chaque étape a sa section dans le rapport avec captures.

## 7. Helpdesk

### 7.1 Base
- **Groupes de techniciens** (GLPI, assignables) : `Support N1` et `Support N2 – Infrastructure`, avec les techniciens LDAP dedans.
- **Calendrier** « Horaires Schaffter Pives » : lundi à vendredi, 07:30–12:00 et 13:00–17:30, avec les jours fériés vaudois de l'année en cours. Il sert pour les SLA.

### 7.2 Catégories de tickets
```
Matériel
├── Poste de travail
├── Imprimante / Étiqueteuse
└── Demande de nouveau matériel
Logiciel
├── Installation
└── Problème / Bug
Réseau
├── Accès réseau
└── VPN / Wi-Fi
Comptes et accès
├── Mot de passe
└── Nouveau compte / Droits
```
Chaque catégorie est visible pour les incidents et/ou les demandes selon ce qui est logique.

### 7.3 Gabarits par défaut
- Un gabarit **Incident** et un gabarit **Demande**, définis comme gabarits par défaut dans l'entité racine (hérités).
- Champs obligatoires : catégorie, lieu, description. Valeurs prédéfinies : urgence « Moyenne ». Masque les champs inutiles pour le profil Self-Service.

### 7.4 SLA
Basés sur le calendrier ci-dessus :

| SLA | Temps de prise en charge (TTO) | Temps de résolution (TTR) | Utilisé pour |
|---|---|---|---|
| Standard | 4 h | 16 h ouvrées (2 jours) | Par défaut |
| Production | 1 h | 8 h ouvrées | Tickets de l'entité Production |
| Urgent | 30 min | 4 h ouvrées | Priorité « Très haute » ou « Majeure » |

- **Escalade** sur le TTR : à 75 % du délai, le ticket est attribué en plus au groupe `Support N2 – Infrastructure`.

### 7.5 Règles métier pour les tickets
Dans cet ordre, avec « Arrêter si correspond » quand c'est logique :
1. Priorité Très haute ou Majeure → SLA **Urgent**
2. Entité du ticket = Production → SLA **Production**
3. Aucun SLA → SLA **Standard**
4. Catégorie dans « Réseau » ou « Comptes et accès » → groupe attribué `Support N2 – Infrastructure`
5. Autres catégories → groupe attribué `Support N1`

### 7.6 Validation de la solution en 48h
- Dans l'entité racine (onglet Assistance) : **fermeture automatique des tickets résolus après 2 jours**, héritée par toutes les entités. Le demandeur a donc 48h pour accepter ou refuser la solution. Sans réponse, le ticket se ferme.
- Vérifie que l'action automatique `closeticket` est active.

### 7.7 Tests à faire et à documenter
Fais chaque test avec les vrais comptes LDAP concernés, et mets dans le rapport un tableau : n°, scénario, compte utilisé, résultat attendu, résultat obtenu, capture.
1. Un employé de Production crée un incident « Matériel → Poste de travail » → groupe Support N1 + SLA Production.
2. Un employé RH crée une demande « Comptes et accès → Mot de passe » → groupe Support N2 + SLA Standard.
3. Un ticket en priorité Majeure → SLA Urgent, quelle que soit l'entité.
4. Le gabarit refuse un ticket sans catégorie ou sans lieu.
5. Un technicien propose une solution, le demandeur **refuse** → le ticket est rouvert.
6. Un technicien propose une solution, le demandeur **ne répond pas** → fermeture automatique. Pour le prouver sans attendre 48h, recule la date de résolution du ticket en base ou utilise un délai de test, puis lance `closeticket`. Remets ensuite 2 jours et explique la méthode.
7. Escalade : simule un ticket qui dépasse 75 % de son TTR → ajout du groupe N2.
8. Un directeur (ex. Marketing) ne voit que les actifs et tickets de son département. Un employé Self-Service ne voit que ses propres tickets.
9. Connexion LDAP réussie avec un compte de chaque profil.

Pas de serveur mail dans le labo : les notifications email sont configurées mais pas envoyées. Dis-le dans le rapport. Si c'est simple, installe un piège à mails local (Mailpit) sur srv-gsi-01 pour montrer les notifications.

## 8. Mises à jour et sauvegardes

- **Debian (toutes les VM)** : `unattended-upgrades` pour les mises à jour de sécurité automatiques, avec un rapport des mises à jour.
- **Sauvegarde GLPI** : script qui fait un `mysqldump` de la base + une archive de `config`, `files`, `marketplace`/`plugins`, exécuté chaque nuit par cron, avec 14 jours de rétention. Teste une **restauration** une fois et documente-la.
- **GLPI et plugin** : procédure de mise à jour écrite (vérifier les releases une fois par mois → snapshot → sauvegarde → mode maintenance → nouvelle version → `bin/console db:update` → vérifications → fin du mode maintenance). Elle doit être **testable** : si une version mineure plus récente existe, fais la mise à jour pour de vrai et documente-la.
- **Agents** : mise à jour par paquet (Linux) et MSI (Windows), avec la même version que le serveur.
- Le rapport contient un **tableau de planification** : quoi, quand, qui, comment.

## 9. Rapport : PDF + wiki

### Sources
Le rapport est écrit en **Markdown, en français**, dans `docs/`, rédigé **au fur et à mesure** et pas à la fin. Un seul contenu sert pour les deux formats.

### Contenu (dans cet ordre)
1. Page de titre (titre, Danis + binôme (*à compléter*), module GSI, CPNV, date)
2. Table des matières
3. Contexte et objectifs
4. Architecture (schéma réseau des VM + tableau des machines de test et de leur OS)
5. Choix techniques : **choix de l'OS (justifié)**, version de GLPI et du plugin, OpenLDAP (et pourquoi on a recréé LIN1), entités vs lieux, choix des CI, SNMP simulé ou réel, nommage
6. Installation : SRV-LIN1-01 / LDAP, puis SRV-GSI-01 / GLPI, étape par étape, avec captures, + la sauvegarde juste après l'installation
7. Mise en place de la sécurité
8. Déroulement de la connexion du LDAP (extension php-ldap, ajout de l'annuaire dans l'interface web, tests, import) et habilitations
9. Structure : entités, lieux, bureaux
10. Saisie manuelle des CI
11. Agents Linux et Windows
12. Découverte et inventaire SNMP
13. Helpdesk : catégories, gabarits, calendrier, SLA, règles, validation 48h
14. Tests du helpdesk (tableau)
15. Mises à jour et sauvegardes (planification)
16. Problèmes rencontrés et solutions (tiré du journal)
17. Conclusion

### Captures d'écran
Utilise Playwright (Chromium headless) pour faire les captures de l'interface GLPI (et de la page de login avec un compte LDAP, des résultats d'inventaire, des tickets de test…), et range-les dans `docs/images/`. Ajoute aussi les sorties de commande importantes en blocs de code.

### PDF
Généré avec **pandoc** (+ moteur LaTeX ou WeasyPrint) : page de titre, table des matières numérotée, captures lisibles. Fichier final : `rendu/Rapport-POC-GLPI-Schaffter-Pives.pdf`. Ouvre-le et vérifie le rendu (les images, les tableaux qui ne débordent pas, les accents).

### Wiki (accessible depuis l'extérieur)
- Site **MkDocs Material** généré depuis le même `docs/`, publié sur **GitHub Pages** dans un dépôt GitHub de mon compte (nom proposé : `poc-glpi-schaffter-pives`).
- **Page d'accueil = page de garde avec toutes les connexions** : tableau de chaque machine (nom, IP, rôle, OS, URL/port, comptes utilisateurs). **Aucun mot de passe sur le wiki public**, puisque la sécurité est évaluée. Écris que les mots de passe sont donnés dans l'annexe du PDF rendu sur Moodle.
- Le PDF contient en **annexe** le tableau complet des connexions **avec** les mots de passe du labo.
- Vérifie que l'URL du wiki répond bien depuis l'extérieur, et donne-la-moi.

## 10. Journal et livrables

- **`JOURNAL.md`** à la racine, rempli en continu : date/heure, ce qui a été fait, chaque problème rencontré (message d'erreur exact, cause, solution). C'est la source de la section « Problèmes rencontrés ».
- **`GUIDE-POC.md`** : mon antisèche pour la semaine 8. Pour chaque exigence technique du cahier des charges : où cliquer dans GLPI pour le **montrer**, et comment le **refaire à la main** (par ex. créer une nouvelle entité, ajouter une plage IP, lancer une tâche de découverte, créer une règle, créer un SLA, importer un utilisateur LDAP). Mets aussi les commandes utiles (statut des services, forcer un inventaire agent, `ldapsearch`…) et les noms des snapshots à restaurer en cas de problème.
- **Checklist finale** : reprends chaque ligne du cahier des charges (exigences techniques + contenu du rapport) et coche-la avec l'endroit où elle est faite et documentée. Rien ne doit manquer.

Arborescence attendue à la fin :
```
poc-glpi/
├── INSTRUCTIONS.md
├── JOURNAL.md
├── GUIDE-POC.md
├── contexte/          (fichiers fournis)
├── infra/             (création des VM, réseau, preseed/cloud-init, autounattend)
├── ldap/              (LDIF, scripts)
├── glpi/              (install, sécurité, scripts API de configuration, sauvegarde)
├── docs/              (rapport Markdown + images, config MkDocs)
├── rendu/             (PDF final)
└── secrets/           (CONNEXIONS-PRIVE.md – gitignoré)
```

## Ce que j'attends en sortie
1. Toutes les VM fonctionnelles et snapshotées, avec tout le cahier des charges réalisé.
2. Le PDF du rapport.
3. L'URL publique du wiki.
4. `GUIDE-POC.md` pour préparer l'évaluation.
5. Un court résumé final : ce qui est fait, ce qui a été simulé ou adapté (LDAP recréé, imprimante simulée…), et ce qui reste éventuellement à faire de mon côté (nom du binôme, relecture).

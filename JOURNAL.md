# Journal du POC GLPI – Schaffter Pives

Format : date/heure – ce qui a été fait – problèmes (message exact, cause, solution).

## 2026-11-05

### ISO
- Debian stable actuelle = **Debian 13.7 « trixie »**. L'ISO présente dans `C:\tech` était une Debian 12.15 (oldstable) : non retenue. Téléchargement de `debian-13.7.0-amd64-netinst.iso` depuis cdimage.debian.org, SHA256 vérifié contre `SHA256SUMS` officiel.
- Windows : ISO déjà disponible `Win11_23H2_French_x64v2.iso` (Windows 11 grand public, 23H2, FR) utilisée à la place de Windows 11 Enterprise Evaluation. Installation sans clé (non activée) suffisante pour le POC.
- ISO rangées dans `iso/` (ignoré par Git).

### Poste hôte
- Hyperviseur : VMware Workstation 17.6.2 (Hyper-V/VBS actif sur l'hôte → VMware utilise l'API Windows Hypervisor Platform).
- Hôte : i5-12500 (6 cœurs / 12 threads), 15,7 Go de RAM, ~230 Go libres.
- Outils installés : GitHub CLI 2.103.3, Git for Windows 2.56, Python 3.12 + `pycdlib` (reconstruction de l'ISO preseed).
- **Problème** : `gh auth login` → `unable to find git executable in PATH; please install Git for Windows before retrying`. Cause : Git absent. Solution : installation de Git (`winget install Git.Git`) puis `gh auth setup-git`.

### Réseau virtuel
- VMware Workstation pour Windows n'autorise qu'**un seul réseau NAT** (VMnet8). Le réseau host-only VMnet2 occupait déjà 10.10.10.0/24.
- Décision : VMnet2 déplacé en 10.10.11.0/24, VMnet8 (NAT) passé en **10.10.10.0/24** (passerelle/DNS 10.10.10.2, hôte 10.10.10.1, DHCP .128–.254 utilisé uniquement pendant l'installation). Les VM ont des IP fixes hors plage DHCP.
- **Problème** : après `vnetlib64 -- set vnet vmnet8 addr 10.10.10.0`, l'adaptateur hôte a changé mais `vmnetnat.conf` / `vmnetdhcp.conf` sont restés en 192.168.92.x, puis le service **VMnetDHCP refusait de démarrer** (« Impossible de démarrer le service VMware DHCP Service »). Diagnostic en lançant `vmnetdhcp.exe -d -f -cf ...` : `No subnet declaration for VMnet8 (192.168.92.1)`. Cause : l'IP hôte de VMnet8 est aussi stockée dans `HKLM\SYSTEM\CurrentControlSet\Services\VMnetDHCP\Parameters\VirtualEthernetSegments\8\HostIpAddress`. Solution : correction des deux fichiers .conf (sauvegardes `*.bak-20261105`) et de la valeur de registre (10.10.10.1), redémarrage des services NAT et DHCP.

### Installation automatisée des VM Debian
- Une seule ISO preseed pour toutes les VM Debian (`infra/build-debian-iso.py`) : ajout de `preseed.cfg` + `postinstall.sh` à la racine de l'ISO, menus BIOS (isolinux) et UEFI (grub) remplacés par une entrée automatique.
- Le nom et l'IP de chaque VM sont passés par le fichier `.vmx` (`guestinfo.poc.hostname`, `guestinfo.poc.ip`) et lus pendant l'installation par `vmware-rpctool` (open-vm-tools) dans `postinstall.sh` : IP fixe, `/etc/hostname`, `/etc/hosts` (toutes les VM en FQDN `schaffter.lan`), SSH par clé uniquement sans root, mises à jour de sécurité automatiques.
- Compte d'administration `danis` (sudo), root verrouillé. Mot de passe aléatoire + clé SSH ed25519 dans `secrets/` (ignoré par Git).
- Création des VM : `infra/new-debian-vms.ps1` (disques, .vmx, démarrage, attente de fin, éjection ISO, snapshot `01-installation-de-base`).
- RAM pendant l'installation : 1 Go pour toutes (l'installateur Debian 13 passe en mode « lowmem » interactif sous ~780 Mo) ; RAM finale appliquée ensuite (srv-gsi-01 3 Go, snmp-printer-01 512 Mo).
- 12:30 → 12:37 : les 4 VM Debian installées en parallèle sans intervention (~7 min). Snapshot `01-installation-de-base` pris VM éteinte pour chacune.
- Vérifications par SSH (clé) : FQDN `*.schaffter.lan`, IP fixe sur `ens192`, accès internet via NAT, résolution `/etc/hosts`, `open-vm-tools` actif, `sudo` demande le mot de passe, connexion SSH par mot de passe refusée (`Permission denied (publickey)`).
- **Problème** : `WARNING: REMOTE HOST IDENTIFICATION HAS CHANGED!` en SSH vers 10.10.10.11. Cause : ancienne entrée dans `known_hosts` de l'hôte (ancien labo sur VMnet2 en 10.10.10.0/24). Solution : `ssh-keygen -R 10.10.10.11`.

### Installation automatisée de win-client-01
- Windows 11 Professionnel (index 6 de l'ISO), `infra/windows/autounattend.xml.tpl` + `setup-win.ps1`, livrés sur une petite ISO séparée (`infra/build-unattend-iso.py`) ; Windows Setup trouve `autounattend.xml` à la racine du 2e lecteur CD.
- VM en BIOS sans vTPM : un vTPM VMware impose de chiffrer la VM. Les contrôles TPM / Secure Boot de Windows 11 sont contournés par les clés `HKLM\SYSTEM\Setup\LabConfig` (acceptable pour un poste de test de labo, à mentionner dans le rapport).
- `setup-win.ps1` (premier logon) : IP fixe 10.10.10.41, DNS/suffixe `schaffter.lan`, fichier hosts, ping entrant autorisé, **suppression des copies de l'unattend (mot de passe en clair) et de l'autologon**, puis extinction → snapshot.
- **Problème** (1er essai) : écran Windows Setup « Windows n'a pas pu analyser ou traiter le fichier de réponses sans assistance (unattend.xml) » à la passe *specialize* ; le PC avait aussi reçu un nom généré (`SCHAFFT-0EEHKQB`). Cause : `DNSDomain` placé dans le composant `Microsoft-Windows-TCPIP` alors qu'il appartient à `Microsoft-Windows-DNS-Client` → toute la passe *specialize* rejetée. Solution : composant corrigé, VM supprimée et réinstallée.
- deb-client-01 et snmp-printer-01 éteintes pendant l'installation de Windows pour libérer de la RAM sur l'hôte.
- 13:25 → 13:32 : 2e essai réussi sans intervention. Nom `WIN-CLIENT-01` (vu dans le bail DHCP VMware), répond au ping sur 10.10.10.41 (preuve que `setup-win.ps1` a tourné). Snapshot `01-installation-de-base`. L'ISO unattend (mot de passe en clair) est supprimée après l'installation.

## 2026-11-19

### Énoncé complémentaire
- Ajout de `contexte/objectif-3-inventaire-agents.txt` (objectif 3 : saisie manuelle, agents Linux/Windows). Nouveauté par rapport à INSTRUCTIONS.md : le rapport doit décrire **les étapes de l'activation des agents** côté GLPI.

### PKI du labo
- `infra/pki/make-pki.sh` : CA « Schaffter Pives Lab CA » (RSA 4096, 10 ans) + certificats serveur srv-lin1-01 et srv-gsi-01 (SAN : FQDN, nom court, IP). Clés dans `secrets/pki/`, certificats publics dans `infra/pki/`.
- **Problème** : `genrsa: Can't open "/c/Users/.../secrets/pki/ca.key" for writing`. Cause : `MSYS_NO_PATHCONV=1` (nécessaire pour que Git Bash ne transforme pas `-subj "/C=CH/..."` en chemin Windows) empêche aussi la conversion des chemins `/c/...` pour openssl.exe. Solution : `cd` à la racine du projet et chemins relatifs.

### Mot de passe d'administration des VM Debian inutilisable → réinstallation
- **Problème** : `sudo: 2 saisies de mots de passe incorrectes` avec le mot de passe de `secrets.json`, sur toutes les VM Debian.
- Diagnostic : le hash du preseed avait été calculé dans PowerShell 5.1 par `$pw | openssl passwd -6 -stdin`. Dans ce terminal, `$OutputEncoding` est UTF-8 **avec BOM** : PowerShell envoie `EF BB BF` + mot de passe + `\r\n` ; openssl retire seulement `\n`. Le mot de passe réellement posé était donc « BOM + mot de passe + `\r` » (vérifié en recalculant le hash avec le même sel). Ce mot de passe ne peut pas être saisi : sudo et la console coupent la saisie au `\r`, et root est verrouillé.
- Piège secondaire pendant le diagnostic : dans Git Bash, `openssl passwd -salt "iwBW/0m..."` donnait un faux résultat, car le sel contient `/` et MSYS le convertissait en chemin → `MSYS_NO_PATHCONV=1` obligatoire.
- Solution : hash recalculé proprement (mot de passe passé en argument, sans pipe PowerShell), garde-fou ajouté dans `new-debian-vms.ps1` (vérifie hash ↔ mot de passe avant de construire l'ISO), puis **réinstallation complète des 4 VM Debian** avec `new-debian-vms.ps1` (elles n'avaient que l'installation de base). Bonne démonstration de la reproductibilité de l'infra. win-client-01 non concernée (mot de passe en clair dans l'unattend).
- Autre correctif d'outillage : `infra/remote-sudo.sh` (exécution de scripts en sudo sur les VM, mot de passe passé par stdin) ; dans Git Bash `$HOME` vaut `/u/`, d'où chemins explicites vers la clé SSH et `known_hosts`.
- 08:19 → 08:28 : réinstallation ; srv-gsi-01 et snmp-printer-01 OK. **Problème** : srv-lin1-01 et deb-client-01 restées bloquées dans l'installateur (plus aucune écriture disque après ~3 min, adresses DHCP .128/.130 toujours actives). Cause probable : échec de téléchargement d'un paquet (réseau instable ce matin, appels GitHub en timeout au même moment) → question « réessayer » de l'installateur. Dans VMware, les onglets pointaient encore vers les anciennes VM supprimées, d'où un affichage « éteinte ». Solution : arrêt, suppression, réinstallation de ces deux VM (`new-debian-vms.ps1 -Only ...`), terminée à 09:01.
- Vérifié après réinstallation : `sudo` fonctionne avec le mot de passe de `secrets.json`.

### Nouveaux énoncés
- `contexte/poc-deroulement-evaluation.txt` (déroulé du POC), `objectif-4-snmp.txt`, `snmp-rappel-fonctionnement.txt` + `snmp-structure-oid.png`. Exigences du POC intégrées dans INSTRUCTIONS.md (section « Exigences du POC ») : comptes de démonstration, catégories imposées, circuit de validation par le responsable, priorité max pour la production, titre obligatoire, SSH par mot de passe sur srv-gsi-01, noms des fermetures du calendrier.
- Ajout de l'utilisateur LDAP `nicolas.jeanneret` (informaticien **non** helpdesker : `g-informatique` sans `g-techniciens`).

### Choix des versions (vérifié sur les releases GitHub le 19.11.2026)
- GLPI : dernière version **12.0.2** (12.11.2026). Plugin GLPI Inventory : dernière version **1.7.0** (06.10.2026), `setup.php` : GLPI min 12.0.0 inclus, max 12.0.99 exclu → **GLPI 12.0.2 est la version la plus récente compatible**. (Le plugin 1.6.x vise GLPI 11.)
- GLPI 12.0.2 : PHP min 8.3, max 8.5 (`src/autoload/constants.php`) ; Debian 13 fournit **PHP 8.4** ✔.
- GLPI Agent : dernière version **1.21** (08.10.2026).

### SRV-LIN1-01 : OpenLDAP
- `ldap/deploy-ldap.sh` (hôte) → `ldap/rebuild-ldap.sh` (serveur) : slapd 2.6.10 installé par debconf, base `dc=schaffter,dc=lan`, modules/overlays `memberof` + `refint`, StartTLS (certificat CA du labo, TLS ≥ 1.2), ACL (glpi-bind en lecture seule sur `ou=users` et `ou=groups`, mots de passe illisibles, anonyme rien), données LDIF (3 OU, compte de service, 24 utilisateurs, 14 groupes), mots de passe posés par `ldappasswd` (hachés {SSHA}), puis `olcSecurity: simple_bind=128` (aucun bind par mot de passe sans TLS), ufw (22 + 389 depuis 10.10.10.0/24).
- Écart assumé : ajout des groupes `g-exploitation` et `g-service-clientele` pour les directeurs de ces deux départements parents (sinon pas de règle d'habilitation possible pour eux).
- **Problème** : `ldap_modify: Other (e.g., implementation specific) error (80) - duplicate index definition for attr "uid"`. Cause : Debian indexe déjà `uid`, `cn` et `member`. Solution : seuls `mail` et `memberOf` sont ajoutés.
- Tests depuis srv-gsi-01 (`ldap/test-ldap-from-gsi.sh`) : 24 utilisateurs / 14 groupes visibles par glpi-bind en StartTLS, `memberOf` présent, bind en clair refusé (`Confidentiality required (13)`), aucun `userPassword` lisible, 0 entrée en anonyme, bind utilisateur OK, certificat vérifié (`Verify return code: 0`). Snapshot `02-ldap-ok`.

### SRV-GSI-01 : GLPI 12.0.2
- `glpi/deploy-glpi.sh <phase>` (hôte) → `glpi/install-glpi.sh` (serveur), phases `system`, `glpi`, `init`, `backup`.
- system : Apache 2.4 + PHP-FPM 8.4 (+ `php8.4-ldap` et toutes les extensions), MariaDB (équivalent de `mariadb-secure-installation` en SQL, base `glpi` utf8mb4, utilisateur `glpi` limité à sa base, fuseaux horaires chargés + `SELECT` sur `mysql.time_zone_name`), vhost HTTPS (DocumentRoot = `glpi/public`, réécriture vers `index.php`, redirection 80 → 443, TLS 1.2/1.3, HSTS), en-têtes de sécurité, sessions PHP `secure`/`httponly`/`samesite=Lax`, ufw 22/80/443, CA du labo dans le magasin système.
- glpi : archive officielle (sha256 `028d9d27…d50359`), code `/var/www/glpi` propriété root ; `config` → `/etc/glpi`, `files` → `/var/lib/glpi`, marketplace → `/var/lib/glpi/marketplace`, logs → `/var/log/glpi` via `inc/downstream.php` + `local_define.php`.
- init : `bin/console database:install` (fr_FR, sans télémétrie), `database:enable_timezones`, fuseau Europe/Zurich, `url_base`, suppression de `install/install.php`, mots de passe forts pour glpi/tech/normal/post-only, désactivation de normal et post-only, super-admin nominatif `dibrahimovic`, politique de mots de passe (12 caractères, chiffre, minuscule, majuscule, symbole), cron système `www-data` chaque minute + actions automatiques en mode CLI, droits 640 sur `/etc/glpi/*`.
- `system:check_requirements` : tout OK (sessions et SELinux « ignorés » en CLI, le contrôle des sessions se fait depuis le web).
- **Problème** : `user:grant -p Super-Admin` → `Profil non trouvé`. Cause : l'option attend l'**ID** du profil. Solution : `-p 4`.
- **Problème** : relance du script → `Le mot de passe a été utilisé trop récemment`. Cause : historique des mots de passe GLPI. Solution : étapes de comptes rendues tolérantes (idempotence).
- **Problème** : en-tête `Server: Apache/2.4.71 (Debian)` malgré `ServerTokens Prod`. Cause : `conf-enabled/security.conf` de Debian (ServerTokens OS) chargé après mon fichier (ordre alphabétique). Solution : fichier renommé `zz-security-hardening.conf` → `Server: Apache`.
- **Problème** : `curl https://...` depuis l'hôte Windows → code `000`. Cause : schannel tente une vérification de révocation impossible pour la CA du labo. Solution côté test : `--ssl-no-revoke` (le serveur était correct).
- **Sauvegarde juste après l'installation** : `/var/backups/glpi/glpi-db-20261119-0901.sql.gz` (119 Ko) + `glpi-files-20261119-0901.tar.gz` (433 Ko, `/etc/glpi` + `/var/lib/glpi`), droits 600. Snapshot `03-glpi-installe`.
- **Problème** : le super-admin `dibrahimovic` arrivait sur l'interface simplifiée (Self-Service). Cause : `user:create` lui attribue aussi le profil par défaut Self-Service, actif à la connexion. Solution : suppression de cette habilitation et `profiles_id=4` (Super-Admin) par défaut, intégré à `install-glpi.sh`.

### 5.1 Connexion LDAP dans l'interface web (Playwright, captures `docs/images/ldap-*.png`)
- Outils : `glpi/ui/glpiui.py` (Chromium headless, `--host-resolver-rules` pour résoudre `srv-gsi-01.schaffter.lan` sans toucher au fichier hosts de l'hôte) ; scripts `01_ldap_create.py`, `02_ldap_configure.py`, `03_ldap_import.py`, `04_ldap_login_test.py`.
- Configuration → Authentification → Annuaires LDAP → Ajouter : serveur `srv-lin1-01.schaffter.lan:389`, filtre `(objectClass=inetOrgPerson)`, BaseDN `dc=schaffter,dc=lan`, bind `cn=glpi-bind,...`, identifiant `uid`, synchronisation `entryuuid`, serveur par défaut.
- **Problème (attendu)** : « Test échoué » juste après l'ajout. Cause : StartTLS pas encore activé, et le serveur refuse tout bind par mot de passe sans chiffrement (`simple_bind=128`). Solution : onglet *Informations avancées* → Utiliser TLS = Oui. Onglet *Tester* : TCP, Base DN, URI, bind et recherche réussis (24 entrées).
- Onglet *Utilisateurs* : nom `sn`, prénom `givenname`, e-mail `mail`, téléphone `telephonenumber`, titre `title`, commentaire `departmentnumber`. Onglet *Groupes* : recherche « Dans les utilisateurs », attribut `memberof`, filtre `(objectClass=groupOfNames)`, membre `member`, utiliser le DN = Oui.
- **Particularité GLPI 12** : les pages sensibles (annuaires LDAP, liaison annuaire) demandent une **ré-authentification** (`/ReAuth/Prompt`) même si l'on est déjà connecté.
- **Problème** : après création de l'annuaire, le super-admin local n'arrivait plus à se connecter (`Votre session a expiré`). Cause : l'annuaire étant « serveur par défaut », la page de login présélectionne la source LDAP. Solution : choisir « Base interne GLPI » dans *Source de connexion* pour les comptes locaux (à rappeler le jour du POC).
- Import : Administration → Groupes → Liaison annuaire LDAP → 14 groupes (trouvés via `memberOf`), puis Administration → Utilisateurs → Liaison annuaire LDAP → Importation de nouveaux utilisateurs. **Problème** : seuls 15 utilisateurs sur 24 importés. Cause : résultats paginés par 15. Solution : deuxième passage (9 restants). Résultat : 24 utilisateurs LDAP, appartenances aux groupes identiques à l'annuaire (ex. g-directeurs 12, g-techniciens 2).
- Test de connexion `julien.favre` (source LDAP) réussi → Self-Service (règle par défaut, avant les habilitations). `glpi/glpi`, `tech/tech`, `normal/normal`, `post-only/postonly` : tous refusés (« Identifiant ou mot de passe incorrect »).
- Synchronisation automatique : `/etc/cron.d/glpi-ldapsync` (`bin/console ldap:synchronize_users`, chaque nuit à 02:15, www-data, journal `/var/log/glpi/ldapsync.log`) ; premier passage : 24 synchronisés. Snapshot `03b-ldap-connecte`.

### API REST pour la configuration
- Phase `api` de `install-glpi.sh` : API activée (`enable_api`), connexion par identifiants désactivée, connexion par jeton activée ; client API dédié limité à l'IP du poste d'administration (10.10.10.1) ; jeton personnel du super-admin. Client Python : `glpi/api/glpiapi.py` (TLS vérifié avec la CA du labo, IP dans le SAN du certificat).
- **Problème** : `ERROR_GLPI_LOGIN_USER_TOKEN` alors que le jeton était en base. Cause : GLPI stocke `glpi_users.api_token` **chiffré** (XChaCha20-Poly1305 avec `/etc/glpi/glpicrypt.key`, base64(nonce + chiffré)) — vérifié en déchiffrant le mot de passe du bind LDAP. Solution : jeton chiffré avec `php -r` + sodium avant l'`UPDATE`.
- **Problème** : `ERROR_GLPI_ADD - Vous n'avez pas les droits requis` à la création de `Informatique` sous `Exploitation`. Cause : la session API ne connaît pas une entité créée après `changeActiveEntities`. Solution : rappel de `changeActiveEntities` après chaque création d'entité.

### 5.2 Entités, 5.4 Lieux, 5.5 Intitulés (`glpi/api/10_structure.py`)
- Entité racine renommée **Schaffter Pives** + 12 entités selon l'organigramme (Exploitation > Informatique/Facilities, Service clientèle > Clientèle Yverdon/Reconvilier).
- Lieux dans l'entité racine, récursifs : 3 sites → bâtiment → 14 bureaux/salles, avec adresse.
- Types (PC fixe, Laptop, Mac, MFP, Étiqueteuse, Switch, Routeur), fabricants, statuts (En stock, En service, En réparation, Au rebut), fournisseurs (Romandie IT Services SA – fictif –, Digitec Galaxus AG).

### 5.3 Habilitations (`glpi/api/20_habilitations.py`)
- Critère `_groups_id` (groupe GLPI importé du LDAP) et `LOGIN`. 27 règles : resp.info → Super-Admin racine (R) ; g-techniciens → Technician racine (R) ; g-direction → Observer racine (R) ; pour chaque département : groupe → Self-Service sur l'entité, groupe + g-directeurs → Observer sur l'entité (R).
- Règle par défaut « Root » (Self-Service à la racine pour tout utilisateur LDAP) **désactivée**, sinon chacun voit toute l'entreprise.
- Application aux comptes existants : suppression des habilitations dynamiques puis `ldap:synchronize_users` (rejoue les règles). Résultat conforme pour les 24 comptes (ex. claire.dubois : Self-Service@Marketing + Observer@Marketing (R)).
- Test : claire.dubois (Observer) ne voit que `MAC-LSN-MKT-001` dans Parc → Ordinateurs.

### 5.5 / 5.6 CI (`glpi/api/30_ci.py`)
- N° d'inventaire automatique : gabarits Ordinateur/Imprimante/Matériel réseau avec `<SP-\g####>` (`\g` = compteur global à tous les types) et `use_autoname_by_entity = 0` (numéros uniques dans toute l'entreprise). GLPI calcule le numéro à l'ouverture d'un formulaire depuis un gabarit (`autoName()` appelé dans le template Twig) ; par l'API, le script applique la même règle (max des SP-#### + 1). Contrôle UI : le gabarit propose SP-0008 après les 7 saisies.
- 7 CI : PC-RCV-PROD-001, LT-YVD-SCY-001, MAC-LSN-MKT-001, **PC-LSN-INF-001** (ajouté pour avoir un PC sur le même site que le switch), MFP-LSN-RH-01, ETQ-YVD-RD-01, SW-LSN-01 (8 ports Gi1/0/x + VLAN de management). Chacun : type, modèle, fabricant, n° de série, n° d'inventaire, entité, lieu, utilisateur, statut, IP si applicable ; infos financières (date et prix d'achat, fournisseur, garantie, commande, n° d'immobilisation, amortissement linéaire 4 ans) ; contrat de maintenance « RIT-2026-014 » lié au fournisseur.
- Liaison réseau : SW-LSN-01 Gi1/0/1 ↔ PC-LSN-INF-001 (10.10.10.102).
- Logiciels/licences : Microsoft 365 Apps (60 licences, racine), Adobe Creative Cloud (5 licences, Marketing).
- Captures : `entites-*`, `lieux-*`, `habilitations-*`, `intitules-*`, `ci-*`.

### 6.1 Inventaire et agents
- Plugin **GLPI Inventory 1.7.0** (phase `plugin`) : archive officielle (sha256 `16443dbf…780bad`) extraite dans `/var/lib/glpi/marketplace` (hors arborescence web), `plugin:install` + `plugin:activate`. ufw : 62354/tcp depuis 10.10.10.0/24 (agent de srv-gsi-01).
- **Activation de l'inventaire** (Administration → Inventaire, `glpi/ui/06_inventory_enable.py`, captures `agents-0*`) : « Inventaire activé », statut par défaut « En service », **authentification des agents = HTTP Basic** (compte `glpi-agent`, mot de passe dans les secrets).
- **Problème** : le bouton Sauvegarder ne faisait rien. Cause : champ obligatoire « Authentification des agents » vide (validation HTML du formulaire). Solution : choix « Authentification basique » (l'option « Aucun » est marquée « non recommandé » par GLPI).
- **Problème (outillage)** : listes déroulantes GLPI = select2 alimentées en ajax ; `select_option` échoue (« did not find some options »). Solution : fonction `select2()` qui ouvre la liste, tape et clique comme un utilisateur.
- Règles d'affectation d'entité à l'import (`glpi/api/40_inventory_rules.py`, Administration → Règles → Affectation d'un élément à une entité) : critère *TAG* → entité. Informatique → Informatique, Production → Production, Finances → Finances & Compta, Imprimantes-RH → Ressources Humaines.
- Agent Linux (`glpi/agent/install-agent-linux.sh`) : paquets .deb officiels 1.21 vérifiés par SHA-256, CA du labo, `server`, `tag`, `user`/`password`, `httpd-trust` = srv-gsi-01, service systemd, premier inventaire `glpi-agent --force`.
  - srv-gsi-01 : TAG `Informatique` + module réseau (`glpi-agent-task-network`) → ordinateur créé dans *Exploitation > Informatique*, statut En service.
  - deb-client-01 : TAG `Production` → premier inventaire envoyé.
- Agent Windows (`glpi/agent/install-agent-windows.ps1`) : MSI officiel 1.21 (SHA-256 vérifié), `msiexec /i … /quiet SERVER=… TAG=Finances CA_CERT_FILE=… USER=… PASSWORD=… EXECMODE=1 RUNNOW=1 ADD_FIREWALL_EXCEPTION=1 HTTPD_TRUST=…`. Pas de SSH ni de VMware Tools sur win-client-01 → script livré sur un CD virtuel (`_iso/win-client-01-agent.iso`, contient les identifiants d'agent, supprimé ensuite) et lancé à la main dans la VM ; il active aussi OpenSSH (clé uniquement) pour l'administration à distance.

### Mots de passe communs (demande de l'utilisateur)
- le mot de passe commun du labo pour tous les comptes saisis à la main : `danis` (4 Debian, `usermod -p` avec un hash SHA-512 calculé sans pipe PowerShell), comptes GLPI locaux (`user:reset_password`), 24 utilisateurs LDAP (`ldappasswd` en StartTLS) et admin de l'annuaire (`olcRootPW`). Politique GLPI : longueur minimale ramenée à 8. Comptes techniques (bind LDAP, BDD, agents, jeton API, communauté SNMP) gardés aléatoires. À présenter dans le rapport comme un choix de labo (en production : mots de passe uniques).
- Les dossiers `/tmp/poc-run.*` du changement n'avaient pas pu être supprimés (sudo avec l'ancien mot de passe juste après le changement) → nettoyés ensuite.

### 6.2 Imprimante simulée (snmp-printer-01)
- Pas d'imprimante réelle. Enregistrement SNMP d'une **vraie Brother HL-5370DW** (fichier de test `tests/snmpsim/brother_hl5370dw.snmprec` du projet LibreNMS, GPL-3.0) rejoué par **snmpsim 1.2.2** : 217 OID (Printer-MIB, Host-Resources, ifTable avec MAC réelles, n° de série réel `B9J154306` dans la MIB privée Brother, compteur 7792 pages, toner/tambour). Modifiés pour le labo seulement : sysName `PRN-RCV-PROD-01`, sysContact, sysLocation, IP 10.10.10.51 (`glpi/snmp/build-snmprec.py`).
- Les walks du dépôt GLPI Agent ont été écartés : ils ne contiennent que le groupe *system* (11 lignes).
- Service systemd `snmpsim` sous un compte dédié (`CAP_NET_BIND_SERVICE`, `ProtectSystem=strict`), communauté v2c aléatoire `sp-lab-…` (= nom du fichier `.snmprec`), ufw : 161/udp depuis 10.10.10.0/24 uniquement. Test : `public` → pas de réponse.
- **Problème** : `No usable temporary directory found in ['/tmp', ...]`. Cause : `ProtectSystem=strict` rend `/tmp` non inscriptible. Solution : `PrivateTmp=yes`.
- **Problème** : `ModuleNotFoundError: No module named 'pysmi'`. Cause : snmpsim 1.2.2 importe pysmi sans le déclarer en dépendance. Solution : `pip install pysmi` dans le venv.
- SNMPv3 (authentification + chiffrement) à proposer comme amélioration en production.

### 6.3 Découverte et inventaire réseau (GLPI Inventory)
1. Agent en service sur srv-gsi-01 avec `glpi-agent-task-network` (voir 6.1).
2. Modules (`07_snmp_setup.py`) : *Découverte réseau* et *Inventaire réseau* désactivés par défaut et activés en **exception pour l'agent de srv-gsi-01** seulement.
3. Plage IP `LAN labo 10.10.10.0/24` (10.10.10.1–254, entité racine). **Problème** : fin de plage enregistrée `101.101.101.254`. Cause : le formulaire recopie automatiquement chaque octet de début dans la fin. Solution : saisir tous les octets de début, puis vider/saisir ceux de fin.
4. Identifiant SNMP `SNMP v2c - labo Schaffter Pives` (Administration → Inventaire → Identifiants SNMP) associé à la plage. Les identifiants par défaut « Public community v1/v2c » ne sont pas utilisés.
5. Tâche « Découverte réseau - LAN labo » : job `networkdiscovery`, cible = plage IP, acteur = agent srv-gsi-01 (`glpi/api/50_snmp_tasks.py` ; les cibles/acteurs sont du JSON dans le job). **Problème** : rien ne se passait. Cause : le job a été créé après le dernier passage de l'action automatique `taskscheduler` (qui prépare les jobs). Solution : `php front/cron.php taskscheduler` puis `glpi-agent --force`. Option « relancer si succès » activée (une tâche active n'est pas modifiable : la désactiver avant).
   Résultat : « Inventorié : 4, Créé : 4 » → imprimante reconnue comme **Imprimante** (modèle « Brother HL-5370DW series », n° de série réel) + 3 actifs non gérés (10.10.10.2, deb-client-01, WIN-CLIENT-01) ; 10.10.10.1 (hôte) et .254 refusés par les règles d'import.
   **Problème connu** : `[http client] authentication required, error status: 500` pour .11 et .20 à chaque découverte. Le même message rejoué avec les identifiants est accepté (`<REPLY/>`) : l'agent envoie certaines réponses sans authentification et GLPI répond 500 au lieu de 401, donc l'agent ne retente pas. Sans impact sur l'imprimante ; à signaler.
6. Import : règle d'entité `Import - nom PRN-RCV-PROD-* -> Production` (rang 0, avant les règles de tag ; sinon l'imprimante prenait l'entité du tag de l'agent scanneur, *Informatique*) → imprimante re-découverte directement dans *Production*. Actif non géré 10.10.10.2 **converti** en matériel réseau (Parc → Actifs non gérés → Actions → Convertir) puis renommé `RT-LAB-NAT-01` (Routeur, salle serveur).
7. Tâche « Inventaire réseau SNMP - équipements importés » (job `networkinventory`, cible = imprimante importée, acteur = srv-gsi-01). Remontée : n° de série, compteur 7792 pages (onglet *Compteurs de pages*), mémoire 32 Mo, toner OK / tambour 68 %, 2 ports avec MAC, firmware (sysDescr), lieu.
   **Problème** : un nouveau lieu « Reconvilier - Usine - Atelier de production B » créé depuis sysLocation. Cause : GLPI rattache le lieu par son nom complet avec « > ». Solution : sysLocation = `Reconvilier > Usine > Atelier de production B`, lieu en double supprimé.
- Captures : `snmp-00` à `snmp-09`.

### 6.1 (suite) Agent Windows
- **Problème** : `Impossible d'appeler une méthode dans une expression Null` à la vérification SHA-256. Cause : GitHub sert `glpi-agent-1.21.sha256` en `application/octet-stream` ; `Invoke-WebRequest` (PowerShell 5.1) renvoie alors un tableau d'octets dans `.Content`. Solution : téléchargement dans un fichier (`-OutFile`) puis `Get-Content`.
- 2e essai : SHA-256 OK (`152bd777…de6c`), `msiexec` code retour 0, service `glpi-agent` démarré (automatique). WIN-CLIENT-01 inventorié (Windows 11 Professionnel) et placé dans *Finances & Compta* par la règle de tag.
- **Problème** : activation d'OpenSSH (pour administrer le poste à distance) : `Set-Service : Le service sshd est introuvable` et `Administrators: Le mappage entre les noms de compte et les ID de sécurité n'a pas été effectué`. Causes : la fonctionnalité Windows OpenSSH.Server ne s'est pas installée (téléchargement Windows Update) et le groupe s'appelle « Administrateurs » sur un Windows français. Décision : OpenSSH retiré du script, inutile pour GLPI (l'inventaire est déclenché par le port 62354 de l'agent). Mot de passe le mot de passe commun du labo posé à la main (`net user danis '<mot de passe commun>'`, apostrophes simples sinon PowerShell interprète `$$`).
- ISO de l'agent (contenait les identifiants d'agent) supprimée.
- Bilan agents : 3 agents (srv-gsi-01, deb-client-01, WIN-CLIENT-01), chacun dans l'entité de son tag. Snapshots `04-inventaire-ok` sur les 5 VM ; clients mis en pause pour économiser la RAM de l'hôte.

### Incident : connexions bloquées après les snapshots avec mémoire
- **Problème** : après les snapshots `04-inventaire-ok` (VM allumées, mémoire incluse), SSH vers srv-gsi-01 et srv-lin1-01 se bloquait juste après `Server accepts key` ; les opérations invité de VMware (`vmrun runProgramInGuest`) aussi ; le web (HTTPS) répondait normalement. Cause probable : ouverture de session bloquée dans l'invité après la reprise (gel de quelques secondes pendant le snapshot mémoire). Solution : redémarrage des deux serveurs (`vmrun reset`, le soft n'aboutissant pas) ; MariaDB a fait sa récupération automatique, tout est reparti. Décision : snapshots suivants pris **VM éteintes** (plus rapides, sans RAM, état cohérent).

### 7. Helpdesk (`glpi/api/60_helpdesk.py`, `glpi/sql/70_helpdesk_forms_profiles.sql`, `glpi/ui/10..14_*.py`)
- Groupes assignables `Support N1` (kevin.morel) et `Support N2 – Infrastructure` (resp.info, kevin.morel). Responsables (is_manager) des groupes de département posés pour la validation (claire.dubois pour g-marketing, etc.) ; ils survivent à la synchronisation LDAP.
- Calendrier « Horaires Schaffter Pives » : lun–ven 07:30–12:00 / 13:00–17:30 ; périodes de fermeture vaudoises **Nouvel-an**, **Pâques** (vendredi saint → lundi de Pâques, 2026 et 2027), Ascension, Lundi de Pentecôte, Fête nationale, Jeûne fédéral, **Noël** (dates fixes perpétuelles, dates mobiles 2026 + 2027 car le POC a lieu en janvier 2027).
- Catégories : arborescence §7.2, « Comptes et accès » renommée **Gestion des accès informatiques** ; catégories du POC **Assistance informatique pour la production** (entité Production) et **Maintenance des serveurs** (entité Informatique) → invisibles hors de leur entité.
- **GLPI 12 : le Self-Service crée ses tickets par le catalogue de services** (formulaires « Signaler un incident » → incident, « Demander un service » → demande), pas par l'ancien formulaire de ticket. Questions *Catégorie* et *Titre* rendues obligatoires (Description l'était déjà) et filtre des catégories par type (incident / demande). Gabarits « Incident » et « Demande » (catégorie, titre, description obligatoires ; urgence Moyenne prédéfinie ; impact masqué) pour la saisie par les techniciens, définis sur l'entité racine et sur chaque catégorie.
- Profil Self-Service : Réservations et FAQ retirés (user1 n'a que Accueil / Catalogue / Tickets).
- SLM « Contrat de service Schaffter Pives » sur le calendrier : Standard (TTO 4 h / TTR 16 h), Production (1 h / 8 h), Urgent (30 min / 4 h) ; niveau d'escalade sur chaque TTR à 75 % (exécution 25 % avant l'échéance) → ajout du groupe Support N2.
- Règles métier (à la création) : 0 groupe demandeur = groupe par défaut ; 1 « Assistance informatique pour la production » → priorité Majeure + SLA Urgent ; 2 priorité Très haute/Majeure → Urgent ; 3 entité Production → SLA Production ; 4 sinon → Standard ; 5 réseau / gestion des accès / serveurs → Support N2 ; 6 sinon → Support N1 ; 7 demande « Gestion des accès informatiques » → **demande de validation au responsable du groupe du demandeur**. Les règles 1-4 et 5-6 ont des critères exclusifs (équivalent de « arrêter si correspond » sans bloquer les règles suivantes).
- Validation de la solution en 48 h : entité racine → Assistance → fermeture automatique des tickets résolus après **2 jours** (hérité) ; actions automatiques `closeticket`, `slaticket` actives.
- **Problème** : aucune demande de validation créée pour la demande de julien.favre. Cause : la règle vise le *responsable du groupe demandeur*, mais le ticket n'avait pas de groupe demandeur (pas de groupe par défaut sur les utilisateurs LDAP). Solution : action « Groupe par défaut » dans les règles d'habilitation des employés + règle ticket 0 « groupe demandeur = groupe par défaut de l'utilisateur ».
- **Problème** : la directrice voyait la validation seulement après changement de profil. Cause : profil actif à la connexion = Self-Service (sans droit de validation). Solution : action « Profil par défaut » = Observer pour les responsables, Technician pour les techniciens, Super-Admin pour resp.info (règle placée en dernier car resp.info est aussi technicien). Observer : bloc « Vos tickets à valider » sur la page d'accueil.

### 7.7 Tests du helpdesk (tous réussis)
| N° | Scénario | Compte | Attendu | Obtenu |
|---|---|---|---|---|
| POC | Demande « Gestion des accès informatiques » | julien.favre (user1) | Catégories prod/serveurs invisibles ; catégorie, titre, description obligatoires ; validation demandée au responsable | OK (ticket 4, validation pour claire.dubois) |
| POC | Incident « Assistance informatique pour la production » | luca.ferrari (user2) | Priorité maximale | OK (ticket 5 : Majeure, SLA Urgent, N1) |
| POC | Incident « Maintenance des serveurs » | nicolas.jeanneret | Ticket créé | OK (ticket 6 : N2, Standard) |
| POC | Validation depuis la page d'accueil | claire.dubois | Demande visible et approuvée | OK (« Vos tickets à valider », validation acceptée) |
| POC | Le helpdesker voit les 3 tickets, résout production + accès | kevin.morel | 3 tickets, 2 résolus | OK |
| T1 | Employé Production, incident Poste de travail | luca.ferrari | N1 + SLA Production | OK (ticket 7) |
| T2 | Employée RH, demande Mot de passe | celine.monnier | N2 + SLA Standard | OK (ticket 8, validation anne.berset) |
| T3 | Ticket priorité Majeure (entité Production) | helpdesk (API) | SLA Urgent | OK (ticket 9) |
| T4 | Ticket sans catégorie / titre | julien.favre | Refusé | OK (« Ce champ est requis ») |
| T5 | Le demandeur refuse la solution | julien.favre | Ticket rouvert | OK (ticket 4 « En cours ») |
| T6 | Pas de réponse à la solution | (cron) | Fermeture auto | OK (ticket 5 clos par `closeticket` après recul de `solvedate` de 3 jours) |
| T7 | Dépassement de 75 % du TTR | (cron) | Ajout Support N2 | OK (ticket 7 : N1 + N2 après `slaticket`) |
| T8 | Visibilité | claire.dubois / julien.favre | Marketing seulement / ses tickets | OK |
| T9 | Connexion LDAP par profil | julien, claire, kevin, resp.info | Self-Service / Observer / Technician / Super-Admin | OK |

### 8. Mises à jour et sauvegardes
- `glpi/backup/glpi-backup.sh` → `/usr/local/sbin`, cron `30 1 * * *` root : `mariadb-dump` + archive `/etc/glpi` et `/var/lib/glpi` (marketplace inclus) + SHA-256, rétention 14 jours, journal `/var/log/glpi/backup.log`.
- **Problème** : avalanche d'avertissements `tar: … l'horodatage 2027-11-19 … est situé dans le futur` au test de restauration. Cause : le cache Symfony de GLPI (`_cache`) utilise la date de modification comme date d'expiration. Solution : `_cache` et `_sessions` exclus de l'archive (régénérés automatiquement) → archive de 4,3 Mo à 2,1 Mo.
- Test de restauration (`glpi-restore-test.sh`) : base restaurée dans `glpi_restore_test` et comparée table par table (identique), fichiers clés présents (`config_db.php`, `glpicrypt.key`, plugin). Réussi.
- `unattended-upgrades` actif sur les VM Debian (`20auto-upgrades`, journaux dans `/var/log/unattended-upgrades/`).
- GLPI 12.0.2 / GLPI Inventory 1.7.0 = dernières versions au 19.11.2026 : pas de mise à jour mineure à tester ; procédure écrite (rapport ch. 13).

### Agents : « Demander un inventaire »
- Le bouton n'est pas sur la fiche de l'agent mais sur la fiche de l'**ordinateur** lié (bloc *Agent*, petite icône à côté du libellé). Test : réponse `Demandé à 12:43:29`, l'agent de srv-gsi-01 lance aussitôt un inventaire puis la tâche SNMP.
- Les agents Linux avaient un port `NULL` en base (l'agent Windows : 62354) ; port 62354 renseigné sur leur fiche (GLPI utilise de toute façon 62354 par défaut).

### Rapport, wiki, guide
- Rapport Markdown dans `docs/` (15 chapitres + page d'accueil du wiki), 125 captures.
- PDF : `infra/doc/build-pdf.py` (pandoc → HTML autonome → Chromium/Playwright → PDF A4 avec page de titre, table des matières numérotée, pieds de page). Écart : pas de LaTeX ni WeasyPrint sur le poste Windows (WeasyPrint demande GTK) ; le rendu Chromium donne le même résultat. L'annexe « Connexions » avec mots de passe est générée depuis `secrets/` au moment de la construction : uniquement dans le PDF.
- **Problème** : `The extension 'attributes' is not supported for markdown` → lecteur pandoc `markdown` simple.
- Wiki MkDocs Material (`mkdocs build --strict` sans erreur) ; page d'accueil = page de garde avec toutes les connexions **sans mot de passe**. Communauté SNMP masquée sur la capture `snmp-04a` ; mot de passe commun retiré du journal et des scripts (lu dans `secrets.json`).
- Contrôle avant publication : chaque valeur de `secrets.json` recherchée dans les 223 fichiers suivis par Git → aucune fuite ; `secrets/`, `iso/`, `rendu/` (PDF avec annexe), `site/` exclus.
- `GUIDE-POC.md` (antisèche semaine 8) et `CHECKLIST.md` (cahier des charges ligne par ligne).

### Répétition générale (03.12.2026)
- `glpi/tests/repetition-poc.py` rejoue tout `poc-deroulement-evaluation.txt` (interface web via Playwright + contrôles par l'API) : console, comptes par défaut, admin, test LDAP, 2 agents (« Demander un inventaire » → nouveau contact), tâches SNMP / découverte (cible, acteur, exécutions), scénario des 3 tickets, validation, résolution, périodes de fermeture. Les tickets de répétition sont purgés à la fin.
- Résultat : **40 / 40 contrôles OK** après correction de 3 faux négatifs du script (message d'échec de connexion, bannière « données de démonstration » masquée mais présente dans le HTML, mauvais onglet LDAP).
- Remarque pour le jour J : l'accueil admin affiche 6 tickets dont 5 « en retard » (tickets de test du 19.11) → les supprimer avant l'évaluation si on veut un tableau de bord propre.

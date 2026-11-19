# Mise en place de la sécurité

## Serveur web et PHP (SRV-GSI-01)

| Mesure | Mise en œuvre | Contrôle |
|---|---|---|
| Seul `glpi/public` est exposé | `DocumentRoot /var/www/glpi/public` + réécriture vers `index.php` (règles de la doc GLPI) | `config`, `files`, `vendor` inaccessibles par le web |
| Données hors du web | `/etc/glpi`, `/var/lib/glpi`, `/var/log/glpi` via `inc/downstream.php` + `local_define.php` | contrôle de prérequis GLPI « Permissions pour les dossiers de données » OK |
| Droits | code `root:root` (lecture seule pour `www-data`) ; `/etc/glpi` `750`, fichiers `640` (clé `glpicrypt.key`, `config_db.php`) | `ls -l /etc/glpi` |
| HTTPS | Certificat signé par la **CA du labo** « Schaffter Pives Lab CA » (SAN : FQDN, nom court, IP), TLS 1.2/1.3 uniquement | `curl --cacert ca.crt https://srv-gsi-01.schaffter.lan/` → 200 |
| HTTP → HTTPS | vhost `:80` : redirection 301 | `curl -I http://10.10.10.20/` → 301 |
| En-têtes | HSTS, `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy`, `Permissions-Policy` ; `ServerTokens Prod`, `ServerSignature Off`, `TraceEnable Off` (`zz-security-hardening.conf`) | `Server: Apache` sans version |
| Cookies de session | `session.cookie_secure = On`, `cookie_httponly = On`, `cookie_samesite = Lax`, `use_strict_mode`, `expose_php = Off` | `Set-Cookie: …; secure; HttpOnly; SameSite=Lax` |
| Installateur | `install/install.php` supprimé | pas d'alerte sur la page d'accueil |
| Données de démonstration | tableaux de bord de démonstration désactivés | |

## Comptes GLPI

- Les 4 comptes par défaut ont un **nouveau mot de passe** ; `normal` et `post-only` sont **désactivés** ; `glpi` est gardé comme compte de secours ; super-admin **nominatif** `dibrahimovic`.
- Contrôle : `glpi/glpi`, `tech/tech`, `normal/normal`, `post-only/postonly` → « Identifiant ou mot de passe incorrect ».

![Connexion glpi/glpi refusée](images/securite-login-glpi-glpi-refuse.png)

- **Politique de mots de passe** des comptes locaux (*Configuration > Générale > Sécurité*) : 8 caractères minimum, chiffre, minuscule, majuscule et symbole obligatoires. Les comptes de l'entreprise s'authentifient au LDAP.
- GLPI 12 demande une **ré-authentification** avant d'ouvrir les pages sensibles (annuaires LDAP, liaison annuaire, inventaire).
- **API REST** activée uniquement pour les scripts de configuration : client API limité à l'IP du poste d'administration, authentification par jeton personnel (stocké chiffré par GLPI), connexion par identifiant/mot de passe désactivée.
- Agents d'inventaire : **authentification HTTP Basic obligatoire** (*Administration > Inventaire > Authentification des agents*).

![Page d'accueil admin sans alerte de sécurité](images/glpi-accueil-admin.png)

## Annuaire (SRV-LIN1-01)

- **StartTLS obligatoire** : `olcSecurity: simple_bind=128` – un bind par mot de passe sans chiffrement est refusé (« Confidentiality required »).
- **ACL** :
  - `userPassword` : modifiable par son propriétaire, utilisable pour l'authentification, illisible par tous les autres ;
  - `cn=glpi-bind` : **lecture seule** de `ou=users` et `ou=groups` (et de la racine pour y chercher), rien d'autre ;
  - chaque utilisateur lit sa propre fiche ; l'accès anonyme ne voit rien.
- Mots de passe hachés `{SSHA}`.

## Systèmes

| Mesure | SRV-GSI-01 | SRV-LIN1-01 | Autres Debian |
|---|---|---|---|
| Pare-feu `ufw` (refus par défaut) | 22, 80, 443 ; 62354 (agent) depuis 10.10.10.0/24 | 22 ; 389 depuis 10.10.10.0/24 | snmp-printer-01 : 22 ; 161/udp depuis 10.10.10.0/24 |
| SSH | `PermitRootLogin no`, clé uniquement ; mot de passe autorisé **seulement pour `danis`** (exigence du POC) | clé uniquement, root interdit | idem |
| root | verrouillé (administration par `sudo` avec mot de passe) | idem | idem |
| Mises à jour | `unattended-upgrades` (sécurité, quotidien) | idem | idem |
| Service SNMP simulé | — | — | compte dédié, `NoNewPrivileges`, `ProtectSystem=strict`, `PrivateTmp`, seule capacité `CAP_NET_BIND_SERVICE` |

## Secrets

- Tous les mots de passe techniques (base de données, bind LDAP, agents, jeton API, communauté SNMP, clés de la CA) sont générés aléatoirement et stockés **uniquement** dans `secrets/` (exclu de Git). Ce wiki public n'en contient aucun ; la communauté SNMP est masquée sur les captures.
- Les scripts reçoivent les secrets par fichiers temporaires effacés après usage, et le mot de passe `sudo` par l'entrée standard (jamais en argument de commande).
- Le mot de passe en clair laissé par l'installation Windows (`Panther\unattend.xml`) est supprimé au premier démarrage.

!!! note "Choix propre au labo"
    Pour faciliter la démonstration, les comptes saisis à la main (compte système, comptes GLPI, comptes LDAP de démonstration) partagent un même mot de passe, donné dans l'annexe du PDF. En production, chaque compte aurait un mot de passe unique (comme les comptes de service ci-dessus) et l'accès SSH par mot de passe serait désactivé.

## Améliorations recommandées pour la production

SNMPv3 au lieu de v2c ; certificats d'une CA d'entreprise (et import de la CA sur les postes par GPO) ; double authentification (2FA) pour les comptes GLPI locaux (disponible dans GLPI 12) ; sauvegardes copiées hors du serveur ; supervision (Wazuh, Zabbix) ; relais mail authentifié pour les notifications.

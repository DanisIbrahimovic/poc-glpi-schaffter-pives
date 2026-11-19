# Problèmes rencontrés et solutions

Tiré du journal de bord (`JOURNAL.md`), qui contient les messages d'erreur exacts.

## Infrastructure

| Problème | Cause | Solution |
|---|---|---|
| VMware n'accepte qu'un réseau NAT, et le réseau prévu (10.10.10.0/24) était déjà pris par VMnet2 | Configuration d'un ancien labo | VMnet2 déplacé en 10.10.11.0/24, VMnet8 (NAT) passé en 10.10.10.0/24 |
| Service DHCP de VMware qui ne démarre plus (`No subnet declaration for VMnet8 (192.168.92.1)`) | L'IP de l'hôte sur VMnet8 est aussi stockée dans le registre (`VMnetDHCP\…\HostIpAddress`) | Fichiers `vmnetnat.conf` / `vmnetdhcp.conf` et valeur de registre corrigés |
| Windows Setup : « Windows n'a pas pu analyser ou traiter le fichier de réponses » | `DNSDomain` placé dans le composant `Microsoft-Windows-TCPIP` au lieu de `Microsoft-Windows-DNS-Client` | Composant corrigé, VM réinstallée automatiquement |
| `sudo` refusait le mot de passe sur toutes les VM Debian | Hash calculé par un pipe PowerShell 5.1 qui ajoute un BOM UTF-8 et `\r` au mot de passe | Hash recalculé proprement, contrôle ajouté au script, 4 VM réinstallées (preuve de reproductibilité) |
| Deux installations Debian bloquées | Téléchargement de paquet échoué (réseau instable) → question de l'installateur | Réinstallation de ces deux VM |
| SSH et opérations VMware bloqués à l'ouverture de session après des snapshots pris VM allumées | Gel de l'invité pendant le snapshot mémoire | Redémarrage des serveurs ; snapshots suivants pris VM éteintes |

## LDAP et GLPI

| Problème | Cause | Solution |
|---|---|---|
| `duplicate index definition for attr "uid"` | Debian indexe déjà `uid`, `cn`, `member` | Seuls `mail` et `memberOf` ajoutés |
| Premier test de l'annuaire LDAP « échoué » dans GLPI | Le serveur refuse tout bind sans chiffrement | *Utiliser TLS* = Oui (StartTLS) |
| `user:grant -p Super-Admin` → « Profil non trouvé » | L'option attend l'ID du profil | `-p 4` |
| En-tête `Server: Apache/2.4 (Debian)` malgré `ServerTokens Prod` | `security.conf` de Debian chargé après notre fichier | Fichier renommé `zz-security-hardening.conf` |
| Le super-admin arrivait sur l'interface simplifiée | `user:create` donne aussi le profil Self-Service par défaut | Habilitation retirée, profil par défaut Super-Admin |
| Le super-admin ne pouvait plus se connecter (« session expirée ») | L'annuaire étant *serveur par défaut*, la page de login présélectionne LDAP | Choisir « Base interne GLPI » pour les comptes locaux |
| Seuls 15 utilisateurs sur 24 importés | Résultats de recherche paginés par 15 | Second passage d'import |
| Jeton API refusé | GLPI stocke `api_token` chiffré avec `glpicrypt.key` | Jeton chiffré (sodium) avant enregistrement |
| Création d'une sous-entité refusée par l'API | La session ne connaît pas l'entité tout juste créée | Rechargement des entités actives après chaque création |

## Inventaire et SNMP

| Problème | Cause | Solution |
|---|---|---|
| Configuration de l'inventaire non enregistrée | Champ obligatoire « Authentification des agents » vide | Authentification basique choisie (plus sûre) |
| Script Windows : `Impossible d'appeler une méthode dans une expression Null` | Fichier SHA-256 servi en `octet-stream`, PowerShell 5.1 renvoie des octets | Téléchargement dans un fichier puis lecture |
| OpenSSH non installé sur Windows, groupe « Administrators » inconnu | Fonctionnalité Windows non téléchargée ; Windows en français (« Administrateurs ») | OpenSSH abandonné (inutile pour GLPI) |
| snmpsim ne démarre pas : `No usable temporary directory` puis `No module named 'pysmi'` | Durcissement systemd (`ProtectSystem=strict`) ; dépendance manquante du paquet | `PrivateTmp=yes` ; `pip install pysmi` |
| Plage IP enregistrée `10.10.10.1 – 101.101.101.254` | Le formulaire recopie les octets du début dans la fin pendant la saisie | Saisie des débuts puis des fins |
| La tâche de découverte ne partait pas | Job créé après le dernier passage de l'action `taskscheduler` | Action lancée (ou attendre 1 min), puis agent forcé |
| Imprimante classée dans *Informatique* | Elle prenait l'entité du tag de l'agent qui scanne | Règle d'entité par nom (`PRN-RCV-PROD-*` → Production) placée en premier |
| Lieu en double créé par l'inventaire SNMP | Le *sysLocation* doit correspondre au nom complet du lieu GLPI (avec « > ») | *sysLocation* corrigé, doublon supprimé |
| Erreurs `authentication required, 500` pour deux hôtes à chaque découverte | L'agent envoie ces deux réponses sans authentification ; GLPI répond 500 au lieu de 401, donc l'agent ne réessaie pas | Sans impact sur l'imprimante ; comportement à signaler aux projets GLPI / GLPI Agent |

## Helpdesk

| Problème | Cause | Solution |
|---|---|---|
| Le Self-Service n'utilise pas le formulaire de ticket classique (seule la description était obligatoire) | GLPI 12 : le Self-Service passe par les **formulaires du catalogue de services** | Questions Catégorie / Titre rendues obligatoires dans les formulaires ; gabarits conservés pour la saisie par les techniciens |
| Pas de demande de validation au responsable | Ticket sans groupe demandeur (aucun groupe par défaut) | Groupe par défaut donné par les règles d'habilitation + règle « groupe demandeur = groupe par défaut » |
| La responsable ne voyait pas la validation à la connexion | Profil actif = Self-Service (sans droit de validation) | Profil par défaut Observer pour les responsables |

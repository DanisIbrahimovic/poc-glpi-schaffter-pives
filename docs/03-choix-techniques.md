# Choix techniques

## Choix de l'OS : Debian 13 « trixie »

Le cahier des charges laisse le libre choix de l'OS. Les serveurs (SRV-GSI-01, SRV-LIN1-01) et les machines Linux du labo tournent sous **Debian GNU/Linux 13.7**, sans interface graphique :

- **Stable et libre** : version *stable* actuelle de Debian (publiée en août 2025, maintenue ~5 ans avec mises à jour de sécurité), sans licence, conforme aux moyens limités de l'entreprise.
- **Compatibilité GLPI** : Debian 13 fournit **PHP 8.4**, dans la plage supportée par GLPI 12.0.2 (PHP 8.3 à 8.5), avec toutes les extensions nécessaires dans les dépôts officiels (dont `php8.4-ldap`), **MariaDB 11.8** et **Apache 2.4**.
- **Annuaire** : OpenLDAP 2.6 (`slapd`) est packagé et maintenu par Debian, avec l'overlay *memberOf* nécessaire à GLPI.
- **Sécurité et maintenance** : `unattended-upgrades` applique automatiquement les correctifs de sécurité ; installation minimale (surface d'attaque réduite).
- **Automatisation** : l'installateur Debian se pilote entièrement par *preseed*, ce qui rend le labo reproductible.
- La Debian 12 présente au départ (oldstable) n'a pas été retenue : PHP 8.2 serait hors de la plage de GLPI 12.

Poste de test Windows : **Windows 11 Professionnel 23H2** (ISO disponible). La VM n'ayant pas de TPM virtuel (VMware impose de chiffrer la VM pour en ajouter un), les contrôles TPM/Secure Boot de l'installation sont contournés (clés `LabConfig`), acceptable pour un poste de test.

## Version de GLPI et du plugin d'inventaire

La découverte réseau et l'inventaire SNMP passent par le plugin **GLPI Inventory** (successeur de FusionInventory). Règle retenue : la version de GLPI la plus récente officiellement compatible avec la dernière version du plugin (vérifié sur les pages *releases* GitHub le 19.11.2026).

| Composant | Version | Justification |
|---|---|---|
| GLPI Inventory (plugin) | **1.7.0** (06.10.2026) | Dernière version ; `setup.php` : GLPI ≥ 12.0.0 et < 12.0.99 |
| GLPI | **12.0.2** (12.11.2026) | Dernière version publiée, dans la plage du plugin |
| GLPI Agent | **1.21** (08.10.2026) | Dernière version, même protocole que le serveur |
| PHP | 8.4 (Debian 13) | GLPI 12.0.2 : PHP min 8.3, max 8.5 |

## OpenLDAP et recréation de LIN1

Le serveur LDAP de LIN1 (SRV-LIN1-01) n'existe plus. Il a été **recréé** sous le même nom avec **OpenLDAP** : solution libre, standard, que GLPI supporte nativement et que l'énoncé désigne (« serveur LDAP de LIN1 »). Base `dc=schaffter,dc=lan`, un groupe `groupOfNames` par département + deux groupes transverses (`g-directeurs`, `g-techniciens`), overlay *memberOf* pour que GLPI lise les groupes de chaque utilisateur, StartTLS obligatoire, compte de service `glpi-bind` en lecture seule. Tout est décrit en fichiers LDIF versionnés (`ldap/`) et l'annuaire se reconstruit par un script.

## Entités ou lieux ?

| Notion GLPI | Représente | Sert à | Chez Schaffter Pives |
|---|---|---|---|
| **Entité** | Une partie de l'organisation | Cloisonner les droits et la visibilité, rattacher le budget | **Un département** de l'organigramme (exigence : organisation *par département*) |
| **Lieu** | Un endroit physique | Permettre au technicien de trouver le matériel, relier un PC à un switch | Site → bâtiment → bureau/salle |

Les deux axes sont indépendants : un ordinateur de *Clientèle Yverdon* (entité) est dans *Yverdon-les-Bains > Bâtiment R&D > Service client Y1* (lieu). Les lieux sont créés dans l'entité racine en mode récursif pour être utilisables par tous les départements.
Le Marketing n'apparaît sur aucun site dans le schéma des sites : il a été placé à **Lausanne**, avec la direction.

## Choix des CI (éléments de configuration)

Selon ITIL, un CI est tout élément à gérer pour fournir un service (matériel, logiciel, personnes, documentation, contrats…). Pour le POC, on gère les CI qui portent la valeur et les risques du parc décrit dans l'organigramme :

| CI gérés | Pourquoi |
|---|---|
| **Ordinateurs** (PC fixes, laptops, Mac) | ~120 postes, cœur du parc et des tickets |
| **Imprimantes** (MFP, étiqueteuses) | 20 MFP et 3 étiqueteuses, compteurs et consommables suivis par SNMP |
| **Matériels réseau** (switch, routeur) | Dépendance de tous les services ; liaison PC ↔ port de switch |
| **Logiciels et licences** | Conformité (nombre de licences) et coûts |
| **Utilisateurs et groupes** | Importés du LDAP : propriétaires des CI, demandeurs, techniciens |
| **Contrats et fournisseurs** | Garantie, maintenance, coûts liés au matériel |

Hors périmètre du POC (à ajouter plus tard) : téléphones, écrans, périphériques, câbles et baies – peu de valeur ou peu d'incidents à ce stade, ou suivis indirectement par l'inventaire agent.

Chaque CI porte trois familles d'informations :

- **techniques** : type, fabricant, modèle, n° de série, OS, IP/MAC, ports ;
- **administratives** : n° d'inventaire automatique (`SP-0001`…), entité, lieu, utilisateur, statut ;
- **financières** : date et prix d'achat, fournisseur, n° de commande et d'immobilisation, garantie, amortissement (linéaire 4 ans), contrat.

## Convention de nommage

`TYPE-SITE-DEPT-NNN`, par exemple `PC-RCV-PROD-001`, `MFP-LSN-RH-01`, `SW-LSN-01`.

| Partie | Valeurs |
|---|---|
| TYPE | PC (fixe), LT (laptop), MAC, MFP, ETQ (étiqueteuse), PRN (imprimante), SW (switch), RT (routeur) |
| SITE | LSN (Lausanne), RCV (Reconvilier), YVD (Yverdon-les-Bains), LAB (infrastructure du labo) |
| DEPT | PROD, SCY / SCR (service client Yverdon / Reconvilier), MKT, RH, FIN, RD, INF… |
| NNN | numéro d'ordre |

Le nom indique immédiatement la nature, le site et le département du matériel ; il est aussi utilisé par une règle d'import (chapitre 10).

## SNMP : imprimante simulée

Aucune imprimante réseau réelle n'est disponible dans le labo. L'imprimante est donc **simulée** : la VM `snmp-printer-01` rejoue avec **snmpsim** l'enregistrement SNMP complet d'une **vraie imprimante Brother HL-5370DW** (217 OID : Printer-MIB, compteur de pages, consommables, interfaces et MAC réelles, n° de série), issu des données de test du projet libre LibreNMS. Seuls le nom, l'emplacement, le contact et l'IP ont été adaptés au labo. GLPI la reconnaît comme une **imprimante** (et non comme un serveur Linux). La communauté SNMP v2c est privée (pas `public`) et limitée au réseau du labo ; **SNMPv3** (authentification + chiffrement) est recommandé en production.

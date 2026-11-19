# Architecture

## Schéma réseau

![Architecture du labo](images/architecture.svg)

Toutes les VM sont sur un réseau virtuel dédié au POC (**VMnet8, NAT, 10.10.10.0/24**) dans VMware Workstation 17.6. La passerelle NAT (10.10.10.2) donne l'accès à Internet pour les paquets et sert de DNS ; les noms `*.schaffter.lan` sont résolus par le fichier `/etc/hosts` (Linux) et `hosts` (Windows) de chaque machine. Les IP sont fixes ; le DHCP VMware (10.10.10.128–254) ne sert que pendant l'installation.

## Machines de test et leur OS

| Machine | Type | OS | IP | RAM / vCPU | Rôle dans le POC |
|---|---|---|---|---|---|
| SRV-GSI-01 | Serveur | Debian GNU/Linux 13.7 (trixie), sans GUI | 10.10.10.20 | 3 Go / 2 | GLPI 12.0.2, plugin GLPI Inventory, agent de scan SNMP |
| SRV-LIN1-01 | Serveur | Debian GNU/Linux 13.7 (trixie), sans GUI | 10.10.10.11 | 1 Go / 1 | Annuaire OpenLDAP |
| deb-client-01 | Poste / serveur Linux | Debian GNU/Linux 13.7 (trixie), sans GUI | 10.10.10.31 | 1 Go / 1 | Agent GLPI Linux (paquet .deb, service systemd) |
| win-client-01 | Poste Windows | Windows 11 Professionnel 23H2 (FR) | 10.10.10.41 | 4 Go / 2 | Agent GLPI Windows (MSI silencieux, service Windows) |
| snmp-printer-01 | Imprimante (simulée) | Debian 13.7 + snmpsim 1.2.2 | 10.10.10.51 | 512 Mo / 1 | Imprimante réseau SNMP (Brother HL-5370DW) |
| RT-LAB-NAT-01 | Routeur (virtuel) | — | 10.10.10.2 | — | Passerelle, découverte sans SNMP puis importée |

## Création des VM (automatisée)

| Élément | Fichier | Principe |
|---|---|---|
| ISO Debian d'installation automatique | `infra/build-debian-iso.py` | Ajoute `preseed.cfg` et `postinstall.sh` à l'ISO officielle *netinst* 13.7 (SHA-256 vérifié) et remplace les menus BIOS/UEFI par une entrée automatique |
| Réponses à l'installateur | `infra/debian/preseed.cfg.tpl` | fr_CH, clavier suisse romand, Europe/Zurich, root désactivé, compte `danis` (sudo), SSH, open-vm-tools, unattended-upgrades |
| Post-installation | `infra/debian/postinstall.sh.tpl` | Lit le nom et l'IP de la VM dans le `.vmx` (`guestinfo.poc.*`) : IP fixe, `/etc/hosts`, SSH par clé sans root |
| Création des VM Debian | `infra/new-debian-vms.ps1` | Disques, `.vmx`, installation des 4 VM en parallèle (~10 min), éjection de l'ISO, snapshot |
| Windows | `infra/windows/autounattend.xml.tpl`, `setup-win.ps1`, `infra/new-windows-vm.ps1` | Windows 11 Pro sans intervention, IP fixe, fichier hosts, suppression du mot de passe en clair laissé par l'installation |

## Snapshots

| Snapshot | Machines | État |
|---|---|---|
| `01-installation-de-base` | toutes | OS installé et configuré |
| `02-ldap-ok` | SRV-LIN1-01 | Annuaire construit et testé |
| `03-glpi-installe` | SRV-GSI-01 | GLPI installé, sécurisé, sauvegardé (avant toute configuration) |
| `03b-ldap-connecte` | SRV-GSI-01 | Annuaire LDAP ajouté et utilisateurs importés |
| `04-inventaire-ok` | toutes | Structure, CI, agents et SNMP opérationnels |
| `05-poc-pret` | toutes | Helpdesk configuré et testé (pris VM éteintes) |

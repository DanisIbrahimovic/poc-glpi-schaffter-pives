# infra/ – Création de l'infrastructure du POC

Hyperviseur : **VMware Workstation 17.6** (hôte Windows 11).

## Réseau

| Élément | Valeur |
|---|---|
| Réseau virtuel | VMnet8 (NAT) |
| Sous-réseau | 10.10.10.0/24 |
| Passerelle + DNS (NAT VMware) | 10.10.10.2 |
| Hôte Windows | 10.10.10.1 |
| DHCP VMware | 10.10.10.128–254 (utilisé uniquement pendant l'installation) |
| Domaine | `schaffter.lan` (résolution par `/etc/hosts` / fichier hosts Windows) |

Reconfiguration de VMnet8 (une fois, en administrateur) : `vnetlib64.exe -- set vnet vmnet8 addr 10.10.10.0`,
`-- set vnet vmnet8 mask 255.255.255.0`, `-- set adapter vmnet8 addr 10.10.10.1`, `-- set nat vmnet8 internalipaddr 10.10.10.2`,
puis mise à jour de `C:\ProgramData\VMware\vmnetnat.conf`, `vmnetdhcp.conf` et de la valeur de registre
`HKLM\SYSTEM\CurrentControlSet\Services\VMnetDHCP\Parameters\VirtualEthernetSegments\8\HostIpAddress`
(voir JOURNAL.md). Plus simple à la main : *Edit → Virtual Network Editor → VMnet8 → Subnet IP 10.10.10.0*.

## Machines

| VM | IP | OS | RAM / vCPU | Disque |
|---|---|---|---|---|
| srv-lin1-01 | 10.10.10.11 | Debian 13.7 (sans GUI) | 1 Go / 1 | 12 Go |
| srv-gsi-01 | 10.10.10.20 | Debian 13.7 (sans GUI) | 3 Go / 2 | 30 Go |
| deb-client-01 | 10.10.10.31 | Debian 13.7 (sans GUI) | 1 Go / 1 | 12 Go |
| win-client-01 | 10.10.10.41 | Windows 11 Pro 23H2 FR | 4 Go / 2 | 64 Go |
| snmp-printer-01 | 10.10.10.51 | Debian 13.7 (sans GUI) | 512 Mo / 1 | 8 Go |

VM stockées hors OneDrive : `%USERPROFILE%\Documents\Virtual Machines\POC-GLPI\`.

## Fichiers

| Fichier | Rôle |
|---|---|
| `build-debian-iso.py` | ISO Debian d'installation automatique : ajoute `preseed.cfg` + `postinstall.sh`, menus BIOS/UEFI automatiques |
| `debian/preseed.cfg.tpl` | Réponses à l'installateur Debian (fr_CH, clavier suisse romand, Europe/Zurich, root désactivé, SSH, open-vm-tools…) |
| `debian/postinstall.sh.tpl` | Lit `guestinfo.poc.hostname` / `guestinfo.poc.ip` du `.vmx` : nom, IP fixe, `/etc/hosts`, SSH par clé sans root, unattended-upgrades |
| `new-debian-vms.ps1` | Crée les VM Debian, lance les installations, éjecte l'ISO, snapshot `01-installation-de-base` |
| `windows/autounattend.xml.tpl` | Installation Windows 11 Pro sans intervention, compte local admin |
| `windows/setup-win.ps1` | Premier démarrage Windows : IP fixe, hosts, ping, nettoyage du mot de passe de l'unattend |
| `build-unattend-iso.py` | Petite ISO contenant `autounattend.xml` + `setup-win.ps1` |
| `new-windows-vm.ps1` | Crée win-client-01, installe, snapshot `01-installation-de-base` |

Les gabarits `*.tpl` contiennent des marqueurs `__ADMIN_USER__`, `__ADMIN_PWHASH__`, `__SSH_PUBKEY__`, remplis
depuis `secrets/secrets.json` (non versionné). Prérequis : Python 3.12 + `pip install pycdlib`.

## Recréer tout

```powershell
.\infra\new-debian-vms.ps1          # ~10 min, les 4 VM Debian en parallèle
.\infra\new-windows-vm.ps1          # ~20-30 min
```

## Snapshots

| Nom | Quand |
|---|---|
| `01-installation-de-base` | Juste après l'installation de l'OS (toutes les VM) |
| `02-ldap-ok` | srv-lin1-01 : annuaire OpenLDAP opérationnel |
| `03-glpi-installe` | srv-gsi-01 : GLPI installé, sécurisé, sauvegardé |
| `04-inventaire-ok` | Agents + SNMP OK |
| `05-helpdesk-ok` | Helpdesk configuré et testé |

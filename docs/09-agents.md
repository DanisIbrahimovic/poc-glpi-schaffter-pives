# Agents Linux et Windows

## Activation des agents dans GLPI

L'inventaire natif de GLPI est désactivé à l'installation. Étapes côté serveur :

1. *Administration > Inventaire > Configuration* : cocher **Inventaire activé** ; *Statut par défaut* = « En service » ; *Authentification des agents* = **Authentification basique** (identifiant + mot de passe que chaque agent devra fournir ; l'option « Aucun » est signalée « non recommandé » par GLPI) → *Sauvegarder*.

![Inventaire désactivé à l'origine](images/agents-01-inventaire-desactive.png)
![Inventaire activé](images/agents-02-inventaire-active.png)

2. *Administration > Règles > Règles d'affectation d'un élément à une entité* : une règle par **tag d'agent** place automatiquement la machine dans le bon département.

| Règle | Critère | Action |
|---|---|---|
| Import - TAG Informatique | Tag d'inventaire = `Informatique` | Entité = Exploitation > Informatique |
| Import - TAG Production | Tag = `Production` | Entité = Production |
| Import - TAG Finances | Tag = `Finances` | Entité = Finances & Compta |

3. Une fois l'agent installé : *Administration > Inventaire > Agents* → l'agent apparaît (nom, version, tag, dernier contact, élément lié). Sur la fiche de l'**ordinateur** lié, bloc *Agent* : l'icône **« Demander un inventaire »** fait contacter l'agent par GLPI (port 62354) qui envoie aussitôt un nouvel inventaire (« Demandé à 12:43:29 ») ; **« Statut de l'agent »** renvoie son état (`waiting`).

![Demander un inventaire depuis la fiche ordinateur](images/agents-04-demander-un-inventaire.png)

![Agents](images/snmp-01-agents.png)

## Agent Linux (deb-client-01 et SRV-GSI-01)

Paquets `.deb` officiels de GLPI Agent 1.21 (script `glpi/agent/install-agent-linux.sh`) :

```
# 1. CA du labo dans le magasin système (le serveur GLPI est en HTTPS)
cp ca.crt /usr/local/share/ca-certificates/schaffter-lab-ca.crt && update-ca-certificates
# 2. Téléchargement + vérification de l'empreinte SHA-256 publiée
curl -LO https://github.com/glpi-project/glpi-agent/releases/download/1.21/glpi-agent_1.21-1_all.deb
curl -LO https://github.com/glpi-project/glpi-agent/releases/download/1.21/glpi-agent-1.21.sha256
grep " glpi-agent_1.21-1_all.deb$" glpi-agent-1.21.sha256 | sha256sum -c -
# (SRV-GSI-01 uniquement : glpi-agent-task-network_1.21-1_all.deb pour la découverte / l'inventaire SNMP)
# 3. Installation
apt install ./glpi-agent_1.21-1_all.deb
```

Configuration `/etc/glpi-agent/conf.d/00-poc.cfg` (droits 600) :

```
server = https://srv-gsi-01.schaffter.lan/
tag = Production
ca-cert-file = /usr/local/share/ca-certificates/schaffter-lab-ca.crt
user = glpi-agent
password = ********
httpd-trust = 127.0.0.1/32,10.10.10.20/32
delaytime = 3600
```

```
systemctl enable --now glpi-agent      # service systemd
glpi-agent --force                     # premier inventaire
[info] sending prolog request to server0
[info] running task Inventory
[info] New inventory from deb-client-01-2026-11-19-09-49-54 for server0 (tag=Production)
```

## Agent Windows (win-client-01)

MSI officiel `GLPI-Agent-1.21-x64.msi`, installé **en ligne de commande silencieuse**, comme par un script de démarrage ou une GPO (script `glpi/agent/install-agent-windows.ps1`, lancé en administrateur) :

```
Import-Certificate -FilePath ca.crt -CertStoreLocation Cert:\LocalMachine\Root
msiexec /i GLPI-Agent-1.21-x64.msi /quiet /norestart ^
   SERVER=https://srv-gsi-01.schaffter.lan/ TAG=Finances ^
   CA_CERT_FILE=C:\ProgramData\SchaffterPives\schaffter-lab-ca.crt ^
   USER=glpi-agent PASSWORD=******** ^
   EXECMODE=1 RUNNOW=1 ADD_FIREWALL_EXCEPTION=1 HTTPD_TRUST=127.0.0.1/32,10.10.10.20/32
```

| Paramètre | Rôle |
|---|---|
| `EXECMODE=1` | agent installé en **service Windows** (démarrage automatique) |
| `RUNNOW=1` | premier inventaire immédiatement après l'installation |
| `ADD_FIREWALL_EXCEPTION=1` | ouvre le port 62354 pour « Forcer un inventaire » depuis GLPI |
| `CA_CERT_FILE` | confiance dans la CA du labo |
| `USER` / `PASSWORD` | authentification exigée par GLPI |

Résultat : code de retour `0`, service `glpi-agent` *Running / Automatic*, empreinte SHA-256 du MSI vérifiée avant installation.

## Résultat : machines inventoriées

| Agent | Tag | Entité d'arrivée | OS remonté |
|---|---|---|---|
| srv-gsi-01 | Informatique | Exploitation > Informatique | Debian GNU/Linux 13 (trixie) |
| deb-client-01 | Production | Production | Debian GNU/Linux 13 (trixie) |
| WIN-CLIENT-01 | Finances | Finances & Compta | Microsoft Windows 11 Professionnel |

Chaque ordinateur inventorié contient matériel (processeur, mémoire, disques, cartes réseau), logiciels installés, OS, IP/MAC, et est mis à jour à chaque contact de l'agent (toutes les heures).

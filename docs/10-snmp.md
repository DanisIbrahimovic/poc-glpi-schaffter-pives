# Découverte et inventaire SNMP

## Rappel : SNMP

Les équipements réseau (imprimantes, switchs, routeurs) embarquent un agent **SNMP** :

- il écoute sur le port **UDP 161** et répond aux requêtes de l'administrateur (ici : l'agent GLPI de SRV-GSI-01) ;
- il peut émettre des alertes (*traps*) sur le port **UDP 162**.

Les informations sont rangées dans une arborescence normalisée, la **MIB** ; chaque nœud a un identifiant numérique, l'**OID**. Exemple : `.1.3.6.1.2.1.1.5.0` = nom de l'équipement (*sysName*), `.1.3.6.1.2.1.43.10.2.1.4.1.1` = compteur de pages (Printer-MIB). Une partie de la MIB est commune à tous les équipements (iso.org.dod.internet.mgmt.mib-2 : *system*, *interfaces*, *ip*…), une autre est propre à chaque constructeur (*enterprises*, ex. `1.3.6.1.4.1.2435` = Brother).

## Équipement de test

Imprimante simulée `snmp-printer-01` (10.10.10.51) : **snmpsim** rejoue l'enregistrement SNMP d'une vraie **Brother HL-5370DW** (voir Choix techniques). Service systemd sous un compte dédié, communauté **SNMP v2c privée** (pas `public`), port 161/udp ouvert seulement au réseau du labo. Test : `snmpget -v2c -c <communauté> 10.10.10.51 1.3.6.1.2.1.1.5.0` → `PRN-RCV-PROD-01` ; avec `public` → aucune réponse.

## Étapes (dans l'ordre de l'énoncé)

Menu du plugin : *Administration > GLPI Inventory*.

![Menu GLPI Inventory](images/snmp-00-menu-glpi-inventory.png)

### 1. Lancer l'agent en tant que service

Sur SRV-GSI-01 : GLPI Agent + module réseau (`glpi-agent-task-network`), service systemd `glpi-agent` actif au démarrage (chapitre 9). Il apparaît dans *Administration > Inventaire > Agents*.

### 2. Activer les modules depuis l'interface web

*GLPI Inventory > Général > Configuration générale > onglet Modules des agents* : **Découverte réseau** et **Inventaire réseau (SNMP)** désactivés par défaut, avec l'agent de **srv-gsi-01** en *exception* (lui seul scanne le réseau) → *Modifier*.

![Modules activés pour srv-gsi-01](images/snmp-02c-modules-enregistres.png)

### 3. Configurer les plages IP à découvrir

*GLPI Inventory > Réseau > Plages IP > Ajouter* : nom `LAN labo 10.10.10.0/24`, début `10.10.10.1`, fin `10.10.10.254`, entité racine.

![Plage IP](images/snmp-03a-plage-ip.png)

### 4. Identifiants SNMP

*Administration > Inventaire > Identifiants SNMP > Ajouter* : `SNMP v2c - labo Schaffter Pives`, version 2c, communauté privée. Puis sur la plage IP, onglet *Identifiants SNMP associés* : ajouter cet identifiant.

![Identifiant SNMP](images/snmp-04a-identifiant-snmp.png)
![Plage IP + identifiant](images/snmp-03b-plage-ip-identifiant.png)

### 5. Créer la tâche de découverte

*GLPI Inventory > Tâches > Gestion des tâches > Ajouter* : `Découverte réseau - LAN labo`, **Active**, *Relancer si succès*. Onglet *Configuration du job* → *Ajouter un job* : méthode **Découverte réseau** ; *Cibles* ⊕ → Plage IP `LAN labo 10.10.10.0/24` ; *Acteurs* ⊕ → Agent `srv-gsi-01` → *Mettre à jour*.

![Tâche et job](images/snmp-05c-job-cibles-acteurs.png)

La tâche est préparée par l'action automatique `taskscheduler` puis exécutée au prochain contact de l'agent (ou immédiatement avec *Forcer le démarrage* / `glpi-agent --force`). Onglet *Exécutions des jobs* : « Inventorié : 4, Créé : 4 ».

![Exécutions de la découverte](images/snmp-05d-executions.png)

### 6. Importer les machines découvertes dans l'inventaire

- L'imprimante répond en SNMP : les **règles d'import** la créent directement comme *Imprimante* (règle « Printer import (by serial) »). Une règle d'affectation d'entité **par nom** la place dans le bon département : `Import - nom PRN-RCV-PROD-* -> Production` (placée avant les règles de tag, sinon elle prendrait l'entité de l'agent qui scanne).
- Les équipements sans SNMP arrivent dans *Parc > Actifs non gérés* (ici la passerelle 10.10.10.2 et les deux postes clients). **Import manuel** : cocher l'actif → *Actions > Convertir* → type *Matériel réseau* → la passerelle devient le routeur `RT-LAB-NAT-01`.

![Actifs non gérés](images/snmp-06a-actifs-non-geres.png)
![Conversion en matériel réseau](images/snmp-06b-convertir-en-materiel-reseau.png)
![Matériels réseau après import](images/snmp-06d-materiels-reseau.png)

### 7. Créer la tâche d'exploration (inventaire) SNMP

*Tâches > Ajouter* : `Inventaire réseau SNMP - équipements importés` ; job **Inventaire réseau (SNMP)**, *Cibles* = l'imprimante importée, *Acteurs* = agent `srv-gsi-01`.

![Tâche d'inventaire SNMP](images/snmp-07c-job-cibles-acteurs.png)

Résultat sur la fiche de `PRN-RCV-PROD-01` (entité Production, lieu *Reconvilier > Usine > Atelier de production B*) :

| Information | Valeur remontée par SNMP |
|---|---|
| Modèle | Brother HL-5370DW series |
| N° de série | B9J154306 |
| Firmware | Brother NC-6800h, Firmware Ver.1.01 |
| Mémoire | 32 Mo |
| Compteur de pages | 7 792 |
| Consommables | toner noir OK, tambour 68 % |
| Ports réseau | 2 interfaces avec leurs adresses MAC |

![Fiche imprimante](images/snmp-08a-imprimante-fiche.png)
![Compteur de pages](images/snmp-08d-imprimante-compteurs.png)
![Cartouches](images/snmp-08c-imprimante-cartouches.png)

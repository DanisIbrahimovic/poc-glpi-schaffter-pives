# Saisie manuelle des CI

L'inventaire automatique ne couvre pas tout : imprimantes, switchs, routeurs ou points d'accès sans agent doivent être saisis à la main (ou découverts par SNMP, chapitre 10).

## Numéro d'inventaire automatique

*Parc > Ordinateurs > Gabarits* (idem imprimantes et matériels réseau) : gabarits « Poste de travail / Imprimante / Matériel réseau Schaffter Pives » avec **Numéro d'inventaire** = `<SP-\g####>` et statut « En service ».

- `####` : compteur sur 4 chiffres ; `\g` : compteur **global** à tous les types de matériel ;
- *Configuration > Générale > Parc* : numérotation automatique **non** liée à l'entité, pour que les numéros soient uniques dans toute l'entreprise.

Quand on crée un élément « à partir d'un gabarit », GLPI calcule le prochain numéro libre :

![Choix du gabarit](images/ci-10-choix-gabarit.png)
![Numéro proposé automatiquement](images/ci-11-gabarit-numero-auto.png)

## Éléments saisis

| Nom | Type | Entité | Lieu | Utilisateur | N° inventaire |
|---|---|---|---|---|---|
| PC-RCV-PROD-001 | Ordinateur – PC fixe (Dell OptiPlex 7020) | Production | Reconvilier > Usine > Atelier de production A | luca.ferrari | SP-0001 |
| LT-YVD-SCY-001 | Ordinateur – Laptop (Lenovo ThinkPad T14) | Clientèle Yverdon | … > Service client Y1 | laura.chevalley | SP-0002 |
| MAC-LSN-MKT-001 | Ordinateur – Mac (MacBook Air M3) | Marketing | Lausanne > Siège > Bureau Marketing 203 | julien.favre | SP-0003 |
| PC-LSN-INF-001 | Ordinateur – PC fixe | Informatique | … > Bureau Informatique 101 | nicolas.jeanneret | SP-0004 |
| MFP-LSN-RH-01 | Imprimante – MFP (HP 4302fdw) | Ressources Humaines | … > Bureau RH 201 | — | SP-0005 |
| ETQ-YVD-RD-01 | Imprimante – Étiqueteuse (Zebra ZD421) | Recherche & Développement | … > Laboratoire R&D 1 | — | SP-0006 |
| SW-LSN-01 | Matériel réseau – Switch (Cisco 9200L) | Informatique | … > Salle serveur 001 | — | SP-0007 |

Plus deux licences : *Microsoft 365 Apps* (60 licences, toute l'entreprise) et *Adobe Creative Cloud* (5 licences, Marketing).

![Ordinateurs](images/ci-01-ordinateurs.png)

**Saisir un ordinateur à la main** : *Parc > Ordinateurs > Ajouter* → choisir le gabarit → onglet principal : *Nom*, *Statut*, *Lieu*, *Type*, *Fabricant*, *Modèle*, *N° de série*, *Utilisateur*, entité (sélecteur d'entité en haut) → *Ajouter*.

![Fiche PC-RCV-PROD-001](images/ci-06-pc-rcv-prod-001-general.png)

**Informations financières** : onglet *Gestion* → date d'achat et de mise en service, fournisseur, n° de commande, n° d'immobilisation, valeur, garantie (durée), **amortissement linéaire sur 4 ans**.

![Informations financières](images/ci-07-pc-rcv-prod-001-financier.png)

**Contrat** : *Gestion > Contrats* → « Maintenance matériel 2026 - Romandie IT » (n° RIT-2026-014, 12 mois, préavis 3 mois) lié au fournisseur ; onglet *Contrats* de chaque CI.

![Contrat](images/ci-08-pc-rcv-prod-001-contrat.png)

## Lien PC ↔ switch

Sur `SW-LSN-01`, onglet *Ports réseau* : 8 ports `GigabitEthernet1/0/1` à `1/0/8` + le VLAN de management (10.10.10.250). Le port Ethernet de `PC-LSN-INF-001` (10.10.10.102) est connecté à `GigabitEthernet1/0/1` : *Ports réseau > [port] > Connecté à*. Le PC et le switch sont sur le **même site** (Lausanne > Siège), ce que les lieux rendent visible pour le technicien.

![Ports du switch](images/ci-09-sw-lsn-01-ports.png)

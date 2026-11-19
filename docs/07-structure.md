# Structure : entités, lieux, bureaux

## Entités (organisation par département)

*Administration > Entités*. L'entité racine est renommée **Schaffter Pives**, puis l'arborescence suit l'organigramme :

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

**Créer une entité à la main** : *Administration > Entités > Ajouter* → *Nom* (ex. `Informatique`), *Comme enfant de* (ex. `Exploitation`) → *Ajouter*. Les paramètres (assistance, gabarits, fermeture automatique) sont hérités de l'entité parente.

![Arborescence des entités](images/entites-01-arborescence.png)

## Lieux et bureaux (géographie)

*Configuration > Intitulés > Lieux*, créés dans l'entité racine en mode **récursif** (visibles par toutes les entités), avec adresse :

```
Lausanne (Avenue de la Gare 10, 1003 Lausanne)
└── Siège
    ├── Salle serveur 001
    ├── Bureau Informatique 101
    ├── Bureau Facilities 102
    ├── Bureau RH 201
    ├── Bureau Finances 202
    ├── Bureau Marketing 203
    └── Direction 301
Reconvilier (Route de Tavannes 5, 2732 Reconvilier)
└── Usine
    ├── Atelier de production A
    ├── Atelier de production B
    ├── Bureau responsable production
    └── Service client R1
Yverdon-les-Bains (Rue de l'Industrie 20, 1400 Yverdon-les-Bains)
└── Bâtiment R&D
    ├── Laboratoire R&D 1
    ├── Bureau R&D 2
    └── Service client Y1
```

![Lieux](images/lieux-01-liste.png)

Les lieux sont indispensables pour situer le matériel et relier un ordinateur à un port de switch (chapitre 8). Le *sysLocation* SNMP de l'imprimante est rempli avec le nom complet du lieu (`Reconvilier > Usine > Atelier de production B`) pour que l'inventaire la rattache au bon bureau.

## Intitulés

*Configuration > Intitulés* :

| Intitulé | Valeurs |
|---|---|
| Types d'ordinateurs | PC fixe, Laptop, Mac |
| Types d'imprimantes | MFP, Étiqueteuse |
| Types de matériels réseau | Switch, Routeur |
| Fabricants | Dell, HP, Lenovo, Apple, Brother, Zebra, Cisco, Microsoft, Adobe |
| Statuts des éléments | En stock, En service, En réparation, Au rebut |
| Modèles | Dell OptiPlex 7020, Lenovo ThinkPad T14 Gen 5, Apple MacBook Air 13 M3, HP Color LaserJet Pro MFP 4302fdw, Zebra ZD421, Cisco Catalyst 9200L-24T-4G |

*Gestion > Fournisseurs* : *Romandie IT Services SA* (fournisseur principal, nom fictif) et *Digitec Galaxus AG*.

![Types d'ordinateurs](images/intitules-01-types-ordinateurs.png)
![Statuts](images/intitules-02-statuts.png)

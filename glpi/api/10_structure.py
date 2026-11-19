"""5.2 Entités (par département), 5.4 Lieux (géographie), 5.5 Intitulés (types, fabricants, statuts, fournisseurs).
Relançable : ne crée que ce qui manque.  Usage : python -I glpi/api/10_structure.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from glpiapi import Glpi  # noqa: E402

ROOT_NAME = "Schaffter Pives"

# Organigramme -> entités (nom, parent, commentaire)
ENTITIES = [
    ("Direction", None, "PDG et comité de direction"),
    ("Marketing", None, "5 employés, 5 ordinateurs Apple, 1 MFP"),
    ("Exploitation", None, "Direction de l'exploitation"),
    ("Informatique", "Exploitation", "Service informatique (responsable informatique)"),
    ("Facilities", "Exploitation", "5 employés, 2 PC, 1 MFP"),
    ("Service clientèle", None, "Direction du service clientèle"),
    ("Clientèle Yverdon", "Service clientèle", "5 vendeurs, 5 SAV, 10 laptops, 2 MFP"),
    ("Clientèle Reconvilier", "Service clientèle", "5 vendeurs, 5 SAV, 10 laptops, 2 MFP"),
    ("Ressources Humaines", None, "2 employées, 2 PC, 1 MFP"),
    ("Finances & Compta", None, "5 employées, 5 PC, 3 MFP"),
    ("Production", None, "Responsable de production Reconvilier : 250 employés, 55 PC, 5 MFP, 1 étiqueteuse"),
    ("Recherche & Développement", None, "20 employés, 30 PC, 3 MFP, 2 étiqueteuses"),
]

SITES = {
    "Lausanne": dict(address="Avenue de la Gare 10", postcode="1003", town="Lausanne", state="Vaud", country="Suisse"),
    "Reconvilier": dict(address="Route de Tavannes 5", postcode="2732", town="Reconvilier", state="Berne", country="Suisse"),
    "Yverdon-les-Bains": dict(address="Rue de l'Industrie 20", postcode="1400", town="Yverdon-les-Bains", state="Vaud", country="Suisse"),
}
# site -> bâtiment -> bureaux
LOCATIONS = {
    "Lausanne": ("Siège", ["Salle serveur 001", "Bureau Informatique 101", "Bureau Facilities 102", "Bureau RH 201",
                           "Bureau Finances 202", "Bureau Marketing 203", "Direction 301"]),
    "Reconvilier": ("Usine", ["Atelier de production A", "Atelier de production B",
                              "Bureau responsable production", "Service client R1"]),
    "Yverdon-les-Bains": ("Bâtiment R&D", ["Laboratoire R&D 1", "Bureau R&D 2", "Service client Y1"]),
}

DROPDOWNS = {
    "ComputerType": ["PC fixe", "Laptop", "Mac"],
    "PrinterType": ["MFP", "Étiqueteuse"],
    "NetworkEquipmentType": ["Switch", "Routeur"],
    "Manufacturer": ["Dell", "HP", "Lenovo", "Apple", "Brother", "Zebra", "Cisco"],
    "State": ["En stock", "En service", "En réparation", "Au rebut"],
}
SUPPLIERS = [
    ("Romandie IT Services SA", "Revendeur et maintenance matériel (fournisseur principal)", "Lausanne"),
    ("Digitec Galaxus AG", "Achats ponctuels de matériel", "Zurich"),
]

GLOBAL = {"entities_id": 0, "is_recursive": 1}


def main():
    g = Glpi()
    print("== 5.2 Entités")
    root = g.call("GET", "Entity/0")
    if root["name"] != ROOT_NAME:
        g.update("Entity", 0, {"name": ROOT_NAME, "comment": "Production industrielle de pives de qualité"})
        print("  entité racine renommée :", ROOT_NAME)
    ids = {ROOT_NAME: 0}
    for name, parent, comment in ENTITIES:
        pid = ids[parent] if parent else 0
        ids[name] = g.ensure("Entity", {"name": name, "entities_id": pid}, {"comment": comment})

    print("== 5.4 Lieux (entité racine, récursifs)")
    for site, (bat, rooms) in LOCATIONS.items():
        s_id = g.ensure("Location", {"name": site, "locations_id": 0}, {**GLOBAL, **SITES[site]})
        b_id = g.ensure("Location", {"name": bat, "locations_id": s_id}, {**GLOBAL, **SITES[site], "building": bat})
        for r in rooms:
            g.ensure("Location", {"name": r, "locations_id": b_id}, {**GLOBAL, **SITES[site], "building": bat, "room": r})

    print("== 5.5 Intitulés")
    for itemtype, names in DROPDOWNS.items():
        for n in names:
            extra = dict(GLOBAL) if itemtype == "State" else {}
            g.ensure(itemtype, {"name": n}, extra)
    for name, comment, town in SUPPLIERS:
        g.ensure("Supplier", {"name": name}, {**GLOBAL, "comment": comment, "town": town, "country": "Suisse"})

    print("Entités :", {k: v for k, v in ids.items()})
    g.close()


if __name__ == "__main__":
    main()

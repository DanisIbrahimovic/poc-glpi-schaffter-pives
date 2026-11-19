"""5.5 / 5.6 – Gabarits (n° d'inventaire automatique), modèles, contrat, logiciels/licences et saisie des CI.
Relançable.  Usage : python -I glpi/api/30_ci.py

Convention de nommage : TYPE-SITE-DEPT-NNN (LSN = Lausanne, RCV = Reconvilier, YVD = Yverdon).
N° d'inventaire : gabarit <SP-\\g####> (\\g = compteur global à tous les types de matériel).
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from glpiapi import Glpi  # noqa: E402

AUTONUM = "<SP-\\g####>"
ASSET_TYPES = ["Computer", "Monitor", "NetworkEquipment", "Peripheral", "Phone", "Printer"]
GLOBAL = {"entities_id": 0, "is_recursive": 1}


def ids(g, itemtype, key="name"):
    return {x[key]: x["id"] for x in g.all(itemtype)}


def next_inventory_number(g):
    """Même logique que DbUtils::autoName() avec \\g : max des SP-#### sur tous les types de matériel + 1."""
    nums = [0]
    for t in ASSET_TYPES:
        for it in g.all(t, is_template=0):
            m = re.fullmatch(r"SP-(\d{4})", it.get("otherserial") or "")
            if m:
                nums.append(int(m.group(1)))
    return f"SP-{max(nums) + 1:04d}"


def main():
    g = Glpi()
    ent = ids(g, "Entity"); ent["Schaffter Pives"] = 0
    loc = ids(g, "Location")
    usr = ids(g, "User")
    sup = ids(g, "Supplier")
    state = ids(g, "State")
    man = ids(g, "Manufacturer")
    ctype, ptype, ntype = ids(g, "ComputerType"), ids(g, "PrinterType"), ids(g, "NetworkEquipmentType")

    print("== Gabarits (n° d'inventaire automatique)")
    for itemtype, tname in (("Computer", "Poste de travail Schaffter Pives"), ("Printer", "Imprimante Schaffter Pives"),
                            ("NetworkEquipment", "Matériel réseau Schaffter Pives")):
        existing = [x for x in g.all(itemtype, is_template=1) if x.get("template_name") == tname]
        if not existing:
            g.add(itemtype, {**GLOBAL, "is_template": 1, "template_name": tname, "otherserial": AUTONUM,
                             "states_id": state["En service"],
                             "comment": "Gabarit : le n° d'inventaire SP-#### est attribué automatiquement"})
            print(f"  + gabarit {itemtype} « {tname} »")

    print("== Modèles")
    cmodel = {n: g.ensure("ComputerModel", {"name": n}) for n in
              ("Dell OptiPlex 7020", "Lenovo ThinkPad T14 Gen 5", "Apple MacBook Air 13 M3")}
    pmodel = {n: g.ensure("PrinterModel", {"name": n}) for n in
              ("HP Color LaserJet Pro MFP 4302fdw", "Zebra ZD421")}
    nmodel = {n: g.ensure("NetworkEquipmentModel", {"name": n}) for n in ("Cisco Catalyst 9200L-24T-4G",)}

    print("== Contrat de maintenance")
    contract = g.ensure("Contract", {"name": "Maintenance matériel 2026 - Romandie IT"},
                        {**GLOBAL, "num": "RIT-2026-014", "begin_date": "2026-01-01", "duration": 12,
                         "notice": 3, "periodicity": 12, "billing": 12,
                         "comment": "Maintenance sur site J+1 des postes, imprimantes et matériels réseau"})
    if not [x for x in g.all("Contract_Supplier") if x["contracts_id"] == contract]:
        g.add("Contract_Supplier", {"contracts_id": contract, "suppliers_id": sup["Romandie IT Services SA"]})

    # name, itemtype, type, modèle, fabricant, entité, lieu, utilisateur, n° série, IP, achat (date, prix, garantie mois)
    ITEMS = [
        ("PC-RCV-PROD-001", "Computer", ctype["PC fixe"], cmodel["Dell OptiPlex 7020"], man["Dell"], "Production",
         "Atelier de production A", "luca.ferrari", "DLX7020-RCV-58Q1", "10.10.10.101", ("2026-03-02", 1149.00, 36)),
        ("LT-YVD-SCY-001", "Computer", ctype["Laptop"], cmodel["Lenovo ThinkPad T14 Gen 5"], man["Lenovo"],
         "Clientèle Yverdon", "Service client Y1", "laura.chevalley", "PF4T14Y-0231", None, ("2026-02-16", 1389.00, 36)),
        ("MAC-LSN-MKT-001", "Computer", ctype["Mac"], cmodel["Apple MacBook Air 13 M3"], man["Apple"], "Marketing",
         "Bureau Marketing 203", "julien.favre", "C02MKT3AIRM3", None, ("2026-01-20", 1499.00, 12)),
        ("PC-LSN-INF-001", "Computer", ctype["PC fixe"], cmodel["Dell OptiPlex 7020"], man["Dell"], "Informatique",
         "Bureau Informatique 101", "nicolas.jeanneret", "DLX7020-LSN-11A7", "10.10.10.102", ("2026-03-02", 1149.00, 36)),
        ("MFP-LSN-RH-01", "Printer", ptype["MFP"], pmodel["HP Color LaserJet Pro MFP 4302fdw"], man["HP"],
         "Ressources Humaines", "Bureau RH 201", None, "CNBRH4302F01", "10.10.10.150", ("2025-11-10", 689.00, 24)),
        ("ETQ-YVD-RD-01", "Printer", ptype["Étiqueteuse"], pmodel["Zebra ZD421"], man["Zebra"],
         "Recherche & Développement", "Laboratoire R&D 1", None, "D4J212700451", None, ("2026-04-07", 449.00, 24)),
        ("SW-LSN-01", "NetworkEquipment", ntype["Switch"], nmodel["Cisco Catalyst 9200L-24T-4G"], man["Cisco"],
         "Informatique", "Salle serveur 001", None, "JAE26110LSN", "10.10.10.250", ("2025-12-01", 1890.00, 60)),
    ]
    TYPEFIELD = {"Computer": ("computertypes_id", "computermodels_id"),
                 "Printer": ("printertypes_id", "printermodels_id"),
                 "NetworkEquipment": ("networkequipmenttypes_id", "networkequipmentmodels_id")}

    print("== Saisie des CI")
    created = {}
    for (name, itemtype, typ, model, manu, entity, location, user, serial, ip, (buy, price, warranty)) in ITEMS:
        it = g.find(itemtype, name=name)
        if it:
            created[name] = (itemtype, it["id"])
            continue
        tf, mf = TYPEFIELD[itemtype]
        fields = {"name": name, "entities_id": ent[entity], tf: typ, mf: model, "manufacturers_id": manu,
                  "locations_id": loc[location], "serial": serial, "otherserial": next_inventory_number(g),
                  "states_id": state["En service"], "contact": user or "",
                  "comment": "Saisie manuelle (POC) - convention TYPE-SITE-DEPT-NNN"}
        if user:
            fields["users_id"] = usr[user]
        if itemtype == "NetworkEquipment":
            fields["ram"] = 2048
        iid = g.add(itemtype, fields)
        created[name] = (itemtype, iid)
        print(f"  + {itemtype} {name} ({fields['otherserial']})")

        # Informations financières (Infocom) : achat, fournisseur, garantie, amortissement linéaire 4 ans
        g.add("Infocom", {"itemtype": itemtype, "items_id": iid, "entities_id": ent[entity],
                          "buy_date": buy, "use_date": buy, "delivery_date": buy, "value": price,
                          "warranty_duration": warranty, "warranty_info": "Garantie constructeur sur site",
                          "suppliers_id": sup["Romandie IT Services SA"], "order_number": f"CMD-{buy[:4]}-{iid:03d}",
                          "immo_number": f"IMMO-{name}", "sink_type": 2, "sink_time": 4, "sink_coeff": 0})
        g.add("Contract_Item", {"contracts_id": contract, "itemtype": itemtype, "items_id": iid})

        # Adresse IP sur un port réseau (le nom réseau porte l'IP)
        if ip:
            port = g.add("NetworkPort", {"itemtype": itemtype, "items_id": iid, "entities_id": ent[entity],
                                         "name": "Ethernet" if itemtype != "NetworkEquipment" else "Vlan1 (management)",
                                         "instantiation_type": "NetworkPortEthernet" if itemtype != "NetworkEquipment"
                                         else "NetworkPortAggregate", "logical_number": 0,
                                         "_create_children": 1, "NetworkName_name": name.lower(),
                                         "NetworkName__ipaddresses": {"-1": ip}})

    print("== Ports du switch et liaison avec PC-LSN-INF-001")
    sw_id = created["SW-LSN-01"][1]
    ports = {p["name"]: p["id"] for p in g.all("NetworkPort") if p["itemtype"] == "NetworkEquipment" and p["items_id"] == sw_id}
    for i in range(1, 9):
        pname = f"GigabitEthernet1/0/{i}"
        if pname not in ports:
            ports[pname] = g.add("NetworkPort", {"itemtype": "NetworkEquipment", "items_id": sw_id,
                                                 "entities_id": ent["Informatique"], "name": pname,
                                                 "logical_number": i, "instantiation_type": "NetworkPortEthernet",
                                                 "comment": "Port d'accès 1 Gbit/s"})
    pc_id = created["PC-LSN-INF-001"][1]
    pc_ports = [p for p in g.all("NetworkPort") if p["itemtype"] == "Computer" and p["items_id"] == pc_id]
    links = g.all("NetworkPort_NetworkPort")
    if pc_ports and not any(pc_ports[0]["id"] in (l["networkports_id_1"], l["networkports_id_2"]) for l in links):
        g.add("NetworkPort_NetworkPort", {"networkports_id_1": ports["GigabitEthernet1/0/1"],
                                          "networkports_id_2": pc_ports[0]["id"]})
        print("  PC-LSN-INF-001 (Ethernet) <-> SW-LSN-01 GigabitEthernet1/0/1")

    print("== Logiciels et licences")
    for sname, editor, entity, lic, number in (
        ("Microsoft 365 Apps for business", "Microsoft", "Schaffter Pives", "Microsoft 365 Business Standard - 2026", 60),
        ("Adobe Creative Cloud", "Adobe", "Marketing", "Adobe Creative Cloud Teams - Marketing", 5),
    ):
        mid = g.ensure("Manufacturer", {"name": editor})
        sid = g.ensure("Software", {"name": sname}, {"entities_id": ent[entity], "is_recursive": 1, "manufacturers_id": mid})
        g.ensure("SoftwareLicense", {"name": lic, "softwares_id": sid},
                 {"entities_id": ent[entity], "is_recursive": 1, "number": number, "expire": "2026-12-31",
                  "otherserial": "", "comment": "Licence par utilisateur, abonnement annuel"})
    g.close()


if __name__ == "__main__":
    main()

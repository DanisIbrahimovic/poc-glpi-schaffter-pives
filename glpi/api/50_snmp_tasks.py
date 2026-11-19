"""6.3 – Tâches GLPI Inventory : découverte réseau (étape 5) et inventaire réseau SNMP (étape 7).
Cibles et acteurs sont stockés en JSON dans le job (format du plugin), comme le fait l'interface.
Usage : python -I glpi/api/50_snmp_tasks.py discovery      (tâche 1 : plage IP, agent srv-gsi-01)
        python -I glpi/api/50_snmp_tasks.py inventory      (tâche 2 : imprimantes/matériels réseau importés)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from glpiapi import Glpi  # noqa: E402


def agent_id(g, host):
    return next(a["id"] for a in g.all("Agent") if a["name"].startswith(host + "-"))


def ensure_task(g, name, comment):
    t = next((t for t in g.all("PluginGlpiinventoryTask") if t["name"] == name), None)
    if t:
        return t["id"]
    return g.add("PluginGlpiinventoryTask", {"name": name, "comment": comment, "entities_id": 0, "is_active": 1})


def ensure_job(g, task_id, name, method, targets, actors, comment):
    jobs = [j for j in g.all("PluginGlpiinventoryTaskjob") if j["plugin_glpiinventory_tasks_id"] == task_id]
    fields = {"name": name, "method": method, "comment": comment,
              "targets": json.dumps(targets), "actors": json.dumps(actors)}
    if jobs:
        g.update("PluginGlpiinventoryTaskjob", jobs[0]["id"], fields)
        return jobs[0]["id"]
    return g.add("PluginGlpiinventoryTaskjob", {"plugin_glpiinventory_tasks_id": task_id, "entities_id": 0, **fields})


def main():
    g = Glpi()
    agent = agent_id(g, "srv-gsi-01")
    if sys.argv[1] == "discovery":
        rng = next(r["id"] for r in g.all("PluginGlpiinventoryIPRange") if r["name"] == "LAN labo 10.10.10.0/24")
        tid = ensure_task(g, "Découverte réseau - LAN labo", "Découverte SNMP de 10.10.10.0/24 par l'agent de srv-gsi-01")
        ensure_job(g, tid, "Découverte 10.10.10.0/24", "networkdiscovery",
                   [{"PluginGlpiinventoryIPRange": str(rng)}], [{"Agent": str(agent)}],
                   "Cible : plage IP du labo ; acteur : agent de srv-gsi-01")
    else:
        targets = [{"Printer": str(p["id"])} for p in g.all("Printer") if p.get("is_dynamic")]
        targets += [{"NetworkEquipment": str(n["id"])} for n in g.all("NetworkEquipment") if n.get("is_dynamic")]
        if not targets:
            sys.exit("Aucun équipement découvert/importé : lancer d'abord la découverte")
        tid = ensure_task(g, "Inventaire réseau SNMP - équipements importés",
                          "Interrogation SNMP des imprimantes et matériels réseau importés")
        ensure_job(g, tid, "Inventaire SNMP", "networkinventory", targets, [{"Agent": str(agent)}],
                   "Cibles : équipements importés après la découverte ; acteur : agent de srv-gsi-01")
        print("cibles :", targets)
    if not g.call("GET", f"PluginGlpiinventoryTask/{tid}")["is_active"]:  # une tâche active n'est pas modifiable
        g.update("PluginGlpiinventoryTask", tid, {"is_active": 1})
    print("tâche", tid, "active")
    g.close()


if __name__ == "__main__":
    main()

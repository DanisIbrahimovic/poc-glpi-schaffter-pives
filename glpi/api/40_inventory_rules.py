"""6.1 – Règles d'affectation d'entité à l'import (RuleImportEntity) selon le TAG de l'agent.
Administration > Règles > Règles d'affectation d'un élément à une entité.
Usage : python -I glpi/api/40_inventory_rules.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from glpiapi import Glpi  # noqa: E402

# TAG de l'agent -> entité
TAGS = {
    "Informatique": "Informatique",          # srv-gsi-01 (agent de scan SNMP)
    "Production": "Production",              # deb-client-01
    "Finances": "Finances & Compta",         # win-client-01
}
# Matériel découvert par SNMP : placé selon son nom (convention TYPE-SITE-DEPT), avant les règles de tag,
# sinon il prendrait l'entité du tag de l'agent qui fait le scan (Informatique).
NAME_PREFIX = {
    "PRN-RCV-PROD": "Production",
}


def main():
    g = Glpi()
    ents = {x["name"]: x["id"] for x in g.all("Entity")}
    existing = {r["name"] for r in g.all("RuleImportEntity") if r.get("sub_type") == "RuleImportEntity"}
    for rank, (tag, ent) in enumerate(TAGS.items(), start=1):
        name = f"Import - TAG {tag} -> {ent}"
        if name in existing:
            continue
        rid = g.add("RuleImportEntity", {"name": name, "sub_type": "RuleImportEntity", "match": "AND",
                                         "is_active": 1, "entities_id": 0, "is_recursive": 1, "ranking": rank,
                                         "condition": 0,
                                         "comment": f"Les machines dont l'agent a le tag {tag} sont placées dans {ent}"})
        g.add("RuleCriteria", {"rules_id": rid, "criteria": "tag", "condition": 0, "pattern": tag})
        g.add("RuleAction", {"rules_id": rid, "action_type": "assign", "field": "entities_id",
                             "value": str(ents[ent])})
        print("  + règle", name)
    for rank, (prefix, ent) in enumerate(NAME_PREFIX.items()):
        name = f"Import - nom {prefix}-* -> {ent}"
        if name in existing:
            continue
        rid = g.add("RuleImportEntity", {"name": name, "sub_type": "RuleImportEntity", "match": "AND",
                                         "is_active": 1, "entities_id": 0, "is_recursive": 1, "ranking": 0,
                                         "condition": 0,
                                         "comment": f"Matériel découvert dont le nom commence par {prefix} -> {ent}"})
        g.add("RuleCriteria", {"rules_id": rid, "criteria": "name", "condition": 4, "pattern": prefix})  # 4 = commence par
        g.add("RuleAction", {"rules_id": rid, "action_type": "assign", "field": "entities_id",
                             "value": str(ents[ent])})
        print("  + règle", name)
    g.close()


if __name__ == "__main__":
    main()

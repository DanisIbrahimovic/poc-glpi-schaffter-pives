"""5.3 Habilitations : règles d'affectation d'habilitations (RuleRight) basées sur les groupes LDAP importés.
- g-techniciens -> Technician sur Schaffter Pives (récursif) ; resp.info -> Super-Admin (récursif)
- g-direction -> Observer sur Schaffter Pives (récursif)
- groupe de département -> Self-Service sur l'entité du département
- groupe de département ET g-directeurs -> Observer sur l'entité du département (récursif)
La règle par défaut « Root » (Self-Service à la racine pour tout utilisateur LDAP) est désactivée.
Usage : python -I glpi/api/20_habilitations.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from glpiapi import Glpi  # noqa: E402

P_SELF, P_OBSERVER, P_SUPERADMIN, P_TECH = 1, 2, 4, 6
DEPTS = {  # groupe LDAP -> entité
    "g-direction": "Direction",
    "g-marketing": "Marketing",
    "g-exploitation": "Exploitation",
    "g-informatique": "Informatique",
    "g-facilities": "Facilities",
    "g-service-clientele": "Service clientèle",
    "g-clientele-yverdon": "Clientèle Yverdon",
    "g-clientele-reconvilier": "Clientèle Reconvilier",
    "g-rh": "Ressources Humaines",
    "g-finances": "Finances & Compta",
    "g-production": "Production",
    "g-rd": "Recherche & Développement",
}


def rule(g, name, criteria, entity, profile, recursive, comment="", default_profile=None, default_group=None):
    """criteria : liste de (critère, valeur). Crée la règle si absente, sinon la laisse telle quelle."""
    existing = [r for r in g.all("RuleRight") if r.get("sub_type") == "RuleRight" and r["name"] == name]
    if existing:
        return existing[0]["id"]
    rid = g.add("RuleRight", {"name": name, "sub_type": "RuleRight", "match": "AND", "is_active": 1,
                              "entities_id": 0, "is_recursive": 1, "condition": 0, "comment": comment})
    for crit, pattern in criteria:
        g.add("RuleCriteria", {"rules_id": rid, "criteria": crit, "condition": 0, "pattern": str(pattern)})
    acts = [("entities_id", entity), ("profiles_id", profile), ("is_recursive", int(recursive))]
    if default_profile:  # profil actif à la connexion
        acts.append(("_profiles_id_default", default_profile))
    if default_group:  # groupe par défaut -> groupe demandeur des tickets (validation par le responsable)
        acts.append(("groups_id", default_group))
    for field, value in acts:
        g.add("RuleAction", {"rules_id": rid, "action_type": "assign", "field": field, "value": str(value)})
    print(f"  + règle {name}")
    return rid


def main():
    g = Glpi()
    groups = {x["name"]: x["id"] for x in g.all("Group")}
    ents = {x["name"]: x["id"] for x in g.all("Entity")}
    ents["Schaffter Pives"] = 0

    for r in g.all("RuleRight"):
        if r.get("sub_type") == "RuleRight" and r["name"] == "Root" and r["is_active"]:
            g.update("RuleRight", r["id"], {"is_active": 0})
            print("  règle par défaut « Root » désactivée")

    rule(g, "Habilitation - Responsable informatique (resp.info)", [("LOGIN", "resp.info")],
         0, P_SUPERADMIN, True, "Responsable informatique : Super-Admin sur toute l'arborescence", P_SUPERADMIN)
    rule(g, "Habilitation - Techniciens (g-techniciens)", [("_groups_id", groups["g-techniciens"])],
         0, P_TECH, True, "Service informatique : profil Technicien sur toute l'arborescence", P_TECH)
    rule(g, "Habilitation - Direction générale (g-direction)", [("_groups_id", groups["g-direction"])],
         0, P_OBSERVER, True, "PDG et comité de direction : Observateur sur toute l'entreprise")
    for grp, ent in DEPTS.items():
        rule(g, f"Habilitation - Employés {ent} ({grp})", [("_groups_id", groups[grp])],
             ents[ent], P_SELF, False, f"Membres de {grp} : Self-Service dans l'entité {ent}",
             default_group=groups[grp])
        rule(g, f"Habilitation - Responsable {ent} ({grp} + g-directeurs)",
             [("_groups_id", groups[grp]), ("_groups_id", groups["g-directeurs"])],
             ents[ent], P_OBSERVER, True, f"Directeur/responsable de {ent} : Observateur sur l'entité et ses sous-entités",
             P_OBSERVER)  # profil par défaut : peut valider les demandes de son équipe
    # resp.info est aussi technicien : sa règle Super-Admin passe en dernier pour que son profil par défaut l'emporte
    rr = [r for r in g.all("RuleRight") if r.get("sub_type") == "RuleRight"]
    me = next(r for r in rr if r["name"] == "Habilitation - Responsable informatique (resp.info)")
    if me["ranking"] <= max(r["ranking"] for r in rr if r["id"] != me["id"]):
        g.update("RuleRight", me["id"], {"ranking": max(r["ranking"] for r in rr) + 1})
    g.close()


if __name__ == "__main__":
    main()

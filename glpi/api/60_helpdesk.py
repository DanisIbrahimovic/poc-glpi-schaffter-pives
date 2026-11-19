"""7. Helpdesk : groupes de support, calendrier + périodes de fermeture, catégories, gabarits, SLA + escalade,
règles métier des tickets, validation par le responsable, fermeture automatique 48 h.
Relançable (ne crée que ce qui manque).  Usage : python -I glpi/api/60_helpdesk.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from glpiapi import Glpi  # noqa: E402

G = {"entities_id": 0, "is_recursive": 1}
UNDER, IS, IS_NOT, NOT_UNDER = 11, 0, 1, 12
INCIDENT, REQUEST = 1, 2
TTR, TTO = 0, 1

# --- Périodes de fermeture (jours fériés vaudois) : fixes = perpétuelles ; mobiles = 2026 et 2027 (POC en janvier 2027)
HOLIDAYS = [
    ("Nouvel-an", "2026-01-01", "2026-01-02", 1, "1er janvier et Saint-Berchtold (2 janvier)"),
    ("Pâques", "2026-04-03", "2026-04-06", 0, "Vendredi saint au lundi de Pâques 2026"),
    ("Pâques", "2027-03-26", "2027-03-29", 0, "Vendredi saint au lundi de Pâques 2027"),
    ("Ascension", "2026-05-14", "2026-05-14", 0, "2026"),
    ("Ascension", "2027-05-06", "2027-05-06", 0, "2027"),
    ("Lundi de Pentecôte", "2026-05-25", "2026-05-25", 0, "2026"),
    ("Lundi de Pentecôte", "2027-05-17", "2027-05-17", 0, "2027"),
    ("Fête nationale", "2026-08-01", "2026-08-01", 1, "1er août"),
    ("Lundi du Jeûne fédéral", "2026-09-21", "2026-09-21", 0, "2026"),
    ("Lundi du Jeûne fédéral", "2027-09-20", "2027-09-20", 0, "2027"),
    ("Noël", "2026-12-25", "2026-12-25", 1, "25 décembre"),
]

# --- Catégories : (nom, parent, incident, demande, entité, récursif)
CATEGORIES = [
    ("Matériel", None, 1, 1, "Schaffter Pives", 1),
    ("Poste de travail", "Matériel", 1, 1, "Schaffter Pives", 1),
    ("Imprimante / Étiqueteuse", "Matériel", 1, 0, "Schaffter Pives", 1),
    ("Demande de nouveau matériel", "Matériel", 0, 1, "Schaffter Pives", 1),
    ("Logiciel", None, 1, 1, "Schaffter Pives", 1),
    ("Installation", "Logiciel", 0, 1, "Schaffter Pives", 1),
    ("Problème / Bug", "Logiciel", 1, 0, "Schaffter Pives", 1),
    ("Réseau", None, 1, 1, "Schaffter Pives", 1),
    ("Accès réseau", "Réseau", 1, 1, "Schaffter Pives", 1),
    ("VPN / Wi-Fi", "Réseau", 1, 1, "Schaffter Pives", 1),
    ("Gestion des accès informatiques", None, 0, 1, "Schaffter Pives", 1),
    ("Mot de passe", "Gestion des accès informatiques", 1, 1, "Schaffter Pives", 1),
    ("Nouveau compte / Droits", "Gestion des accès informatiques", 0, 1, "Schaffter Pives", 1),
    # Catégories imposées par le POC, visibles seulement dans leur entité
    ("Assistance informatique pour la production", None, 1, 0, "Production", 0),
    ("Maintenance des serveurs", None, 1, 0, "Informatique", 0),
]

# SLA : nom -> (TTO, unité, TTR, unité, escalade en secondes avant l'échéance TTR = 25 % du TTR)
SLAS = {
    "Standard": (4, "hour", 16, "hour", -4 * 3600),
    "Production": (1, "hour", 8, "hour", -2 * 3600),
    "Urgent": (30, "minute", 4, "hour", -1 * 3600),
}


def ensure_link(g, itemtype, fields):
    for x in g.all(itemtype):
        if all(str(x.get(k)) == str(v) for k, v in fields.items()):
            return x["id"]
    return g.add(itemtype, fields)


def ensure_rule(g, name, ranking, match, criteria, actions, comment, condition=1):
    for r in g.all("RuleTicket"):
        if r.get("sub_type") == "RuleTicket" and r["name"] == name:
            return r["id"]
    rid = g.add("RuleTicket", {"name": name, "sub_type": "RuleTicket", "match": match, "is_active": 1,
                               "ranking": ranking, "condition": condition, "comment": comment, **G})
    for crit, cond, pattern in criteria:
        g.add("RuleCriteria", {"rules_id": rid, "criteria": crit, "condition": cond, "pattern": str(pattern)})
    for atype, field, value in actions:
        g.add("RuleAction", {"rules_id": rid, "action_type": atype, "field": field, "value": str(value)})
    print("  + règle", name)
    return rid


def main():
    g = Glpi()
    ents = {x["name"]: x["id"] for x in g.all("Entity")}
    ents["Schaffter Pives"] = 0
    users = {x["name"]: x["id"] for x in g.all("User")}
    groups = {x["name"]: x["id"] for x in g.all("Group")}

    print("== 7.1 Groupes de techniciens")
    n1 = g.ensure("Group", {"name": "Support N1"}, {**G, "is_assign": 1, "is_requester": 0, "is_notify": 1,
                                                   "comment": "Premier niveau : postes, imprimantes, logiciels"})
    n2 = g.ensure("Group", {"name": "Support N2 – Infrastructure"},
                  {**G, "is_assign": 1, "is_requester": 0, "is_notify": 1,
                   "comment": "Deuxième niveau : réseau, comptes et accès, serveurs ; escalade des SLA"})
    for grp, login in ((n1, "kevin.morel"), (n2, "resp.info"), (n2, "kevin.morel")):
        ensure_link(g, "Group_User", {"groups_id": grp, "users_id": users[login]})

    print("== Responsables des groupes de département (pour la validation des demandes)")
    managers = {"g-marketing": "claire.dubois", "g-rh": "anne.berset", "g-finances": "philippe.buhler",
                "g-production": "michel.tschanz", "g-rd": "patrick.vuilleumier", "g-facilities": "nathalie.girard",
                "g-informatique": "resp.info", "g-clientele-yverdon": "thomas.jaquet",
                "g-clientele-reconvilier": "pierre.gerber", "g-direction": "laurent.schaffter"}
    links = g.all("Group_User")
    for grp, login in managers.items():
        for l in links:
            if l["groups_id"] == groups[grp] and l["users_id"] == users[login] and not l.get("is_manager"):
                g.update("Group_User", l["id"], {"is_manager": 1})
                print(f"  {login} responsable de {grp}")

    print("== 7.1 Calendrier « Horaires Schaffter Pives »")
    cal = g.ensure("Calendar", {"name": "Horaires Schaffter Pives"},
                   {**G, "comment": "Lundi-vendredi 07:30-12:00 et 13:00-17:30, fériés vaudois"})
    for day in range(1, 6):  # 1 = lundi … 5 = vendredi
        for begin, end in (("07:30:00", "12:00:00"), ("13:00:00", "17:30:00")):
            ensure_link(g, "CalendarSegment", {"calendars_id": cal, "day": day, "begin": begin, "end": end})
    existing = {(h["name"], h["begin_date"]) for h in g.all("Holiday")}
    for name, b, e, perp, comment in HOLIDAYS:
        if (name, b) not in existing:
            hid = g.add("Holiday", {**G, "name": name, "begin_date": b, "end_date": e, "is_perpetual": perp,
                                    "comment": comment})
            print(f"  + fermeture {name} {b}")
        else:
            hid = next(h["id"] for h in g.all("Holiday") if h["name"] == name and h["begin_date"] == b)
        ensure_link(g, "Calendar_Holiday", {"calendars_id": cal, "holidays_id": hid})

    print("== 7.2 Catégories de tickets")
    cats = {}
    for name, parent, inc, req, ent, rec in CATEGORIES:
        cats[name] = g.ensure("ITILCategory", {"name": name, "itilcategories_id": cats[parent] if parent else 0},
                              {"entities_id": ents[ent], "is_recursive": rec, "is_incident": inc, "is_request": req,
                               "is_problem": 1, "is_change": 0, "is_helpdeskvisible": 1})

    print("== 7.3 Gabarits Incident / Demande (champs obligatoires : catégorie, titre, description ; urgence Moyenne)")
    tpl = {}
    for t, label in ((INCIDENT, "Incident"), (REQUEST, "Demande")):
        tid = g.ensure("TicketTemplate", {"name": f"Gabarit {label} - Schaffter Pives"},
                       {**G, "comment": f"Gabarit par défaut des tickets de type {label}"})
        tpl[t] = tid
        for num in (7, 1, 21):  # 7 = catégorie, 1 = titre, 21 = description
            ensure_link(g, "TicketTemplateMandatoryField", {"tickettemplates_id": tid, "num": num})
        ensure_link(g, "TicketTemplatePredefinedField", {"tickettemplates_id": tid, "num": 10, "value": 3})  # urgence
        ensure_link(g, "TicketTemplateHiddenField", {"tickettemplates_id": tid, "num": 11})  # impact (calculé)
    # Gabarit par type sur chaque catégorie + gabarit par défaut de l'entité racine (hérité)
    for name, cid in cats.items():
        g.update("ITILCategory", cid, {"tickettemplates_id_incident": tpl[INCIDENT],
                                       "tickettemplates_id_demand": tpl[REQUEST]})
    g.update("Entity", 0, {"tickettemplates_id": tpl[INCIDENT]})

    print("== 7.4 SLA (niveau de service « Contrat de service Schaffter Pives ») + escalade à 75 % du TTR")
    slm = g.ensure("SLM", {"name": "Contrat de service Schaffter Pives"},
                   {**G, "calendars_id": cal, "use_ticket_calendar": 0,
                    "comment": "SLA basés sur le calendrier Horaires Schaffter Pives"})
    sla = {}
    for name, (tto, utto, ttr, uttr, esc) in SLAS.items():
        sla[(name, TTO)] = g.ensure("SLA", {"name": f"{name} - prise en charge", "slms_id": slm},
                                    {**G, "type": TTO, "number_time": tto, "definition_time": utto,
                                     "calendars_id": cal, "end_of_working_day": 0, "use_ticket_calendar": 0})
        sla[(name, TTR)] = g.ensure("SLA", {"name": f"{name} - résolution", "slms_id": slm},
                                    {**G, "type": TTR, "number_time": ttr, "definition_time": uttr,
                                     "calendars_id": cal, "end_of_working_day": 0, "use_ticket_calendar": 0})
        lvl = g.ensure("SlaLevel", {"name": f"Escalade {name} : 75 % du TTR", "slas_id": sla[(name, TTR)]},
                       {**G, "execution_time": esc, "is_active": 1, "match": "AND"})
        ensure_link(g, "SlaLevelAction", {"slalevels_id": lvl, "action_type": "assign",
                                          "field": "_groups_id_assign", "value": n2})

    print("== 7.5 Règles métier des tickets (à la création)")
    prod, cprod = ents["Production"], cats["Assistance informatique pour la production"]
    reseau, acces, serveurs = cats["Réseau"], cats["Gestion des accès informatiques"], cats["Maintenance des serveurs"]
    ensure_rule(g, "0. Groupe demandeur = groupe par défaut du demandeur", 0, "OR",
                [("type", IS, INCIDENT), ("type", IS, REQUEST)],
                [("defaultfromuser", "_groups_id_requester", 1)],
                "Nécessaire à la validation par le responsable du groupe du demandeur (règle 7)")
    ensure_rule(g, "1. Production : assistance informatique -> priorité Majeure + SLA Urgent", 1, "AND",
                [("itilcategories_id", IS, cprod)],
                [("assign", "priority", 6), ("assign", "slas_id_tto", sla[("Urgent", TTO)]),
                 ("assign", "slas_id_ttr", sla[("Urgent", TTR)])],
                "Exigence du POC : les tickets « Assistance informatique pour la production » ont la priorité maximale")
    ensure_rule(g, "2. SLA Urgent : priorité Très haute ou Majeure", 2, "OR",
                [("priority", IS, 5), ("priority", IS, 6)],
                [("assign", "slas_id_tto", sla[("Urgent", TTO)]), ("assign", "slas_id_ttr", sla[("Urgent", TTR)])],
                "Quelle que soit l'entité")
    ensure_rule(g, "3. SLA Production : tickets de l'entité Production", 3, "AND",
                [("entities_id", IS, prod), ("priority", IS_NOT, 5), ("priority", IS_NOT, 6),
                 ("itilcategories_id", IS_NOT, cprod)],
                [("assign", "slas_id_tto", sla[("Production", TTO)]), ("assign", "slas_id_ttr", sla[("Production", TTR)])],
                "Critères exclusifs des règles 1-2 : équivaut à « arrêter si correspond »")
    ensure_rule(g, "4. SLA Standard : tous les autres tickets", 4, "AND",
                [("entities_id", IS_NOT, prod), ("priority", IS_NOT, 5), ("priority", IS_NOT, 6)],
                [("assign", "slas_id_tto", sla[("Standard", TTO)]), ("assign", "slas_id_ttr", sla[("Standard", TTR)])],
                "Aucun autre SLA -> Standard")
    ensure_rule(g, "5. Groupe Support N2 : réseau, comptes et accès, serveurs", 5, "OR",
                [("itilcategories_id", UNDER, reseau), ("itilcategories_id", UNDER, acces),
                 ("itilcategories_id", IS, serveurs)],
                [("assign", "_groups_id_assign", n2)], "")
    ensure_rule(g, "6. Groupe Support N1 : autres catégories", 6, "AND",
                [("itilcategories_id", NOT_UNDER, reseau), ("itilcategories_id", NOT_UNDER, acces),
                 ("itilcategories_id", IS_NOT, serveurs)],
                [("assign", "_groups_id_assign", n1)], "")
    ensure_rule(g, "7. Validation : demande de gestion des accès -> responsable du demandeur", 7, "AND",
                [("itilcategories_id", UNDER, acces), ("type", IS, REQUEST)],
                [("add_validation", "users_id_validate_requester_supervisor", 1)],
                "Le responsable du groupe du demandeur (ex. directrice Marketing) approuve la demande")

    print("== 7.6 Validation de la solution en 48 h : fermeture automatique des tickets résolus après 2 jours")
    g.update("Entity", 0, {"autoclose_delay": 2})
    for c in g.all("CronTask"):
        if c["name"] in ("closeticket", "slaticket", "olaticket") and c["state"] != 1:
            g.update("CronTask", c["id"], {"state": 1})
            print("  action automatique activée :", c["name"])
    g.close()


if __name__ == "__main__":
    main()

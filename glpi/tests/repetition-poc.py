"""Répétition générale de l'évaluation (contexte/poc-deroulement-evaluation.txt), point par point, avec bilan OK / ÉCHEC.

- Vérifications par l'interface web (Playwright, comme l'évaluateur) et contrôles de données par l'API REST.
- Les 3 tickets du scénario sont créés avec le suffixe « (répétition) », traités, puis purgés à la fin
  (--garder pour les conserver) : la base revient à son état d'avant.
- Captures dans rendu/repetition-AAAA-MM-JJ/ (hors Git), pas dans docs/images/.
Usage : python -I glpi/tests/repetition-poc.py [--garder]
"""
import datetime
import importlib.util
import socket
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "glpi" / "ui"))
sys.path.insert(0, str(ROOT / "glpi" / "api"))
import glpiui  # noqa: E402
from glpiapi import Glpi  # noqa: E402
from glpiui import SECRETS, admin_login, browser, goto, login, settle  # noqa: E402


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / "glpi" / "ui" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


tickets_ui = load("10_poc_tickets")
resol_ui = load("11_poc_validation_resolution")

OUT = ROOT / "rendu" / f"repetition-{datetime.date.today():%Y-%m-%d}"
OUT.mkdir(parents=True, exist_ok=True)
glpiui.IMG = OUT  # les captures des fonctions réutilisées vont aussi dans OUT
LDAP = tickets_ui.LDAP
PW = tickets_ui.PW
SUFFIX = " (répétition)"
T_ACCES = "Accès au logiciel de CAO SolidWorks" + SUFFIX
T_PROD = "Poste de l'atelier B bloqué" + SUFFIX
T_SRV = "Espace disque faible sur SRV-LIN1-01" + SUFFIX
RESULTS = []


def check(section, label, ok, detail=""):
    RESULTS.append((section, label, bool(ok), detail))
    print(f"  [{'OK' if ok else 'ÉCHEC'}] {section} – {label}" + (f" ({detail})" if detail else ""))


def shot(page, name):
    page.screenshot(path=str(OUT / f"{name}.png"), full_page=True)


def main_text(page):
    return page.locator("main").inner_text() if page.locator("main").count() else page.inner_text("body")


# ---------------------------------------------------------------- Console
def console():
    for host, ip in (("srv-gsi-01", "10.10.10.20"), ("srv-lin1-01", "10.10.10.11")):
        try:
            with socket.create_connection((ip, 22), timeout=5) as s:
                banner = s.recv(64).decode(errors="replace").strip()
            check("Console", f"SSH ouvert sur {host} ({ip})", banner.startswith("SSH-"), banner)
        except OSError as e:
            check("Console", f"SSH ouvert sur {host} ({ip})", False, str(e))


# ---------------------------------------------------------------- Interface web
def interface_web():
    for user, pw in (("glpi", "glpi"), ("tech", "tech"), ("normal", "normal"), ("post-only", "postonly")):
        with browser() as ctx:
            page = ctx.new_page()
            login(page, user, pw, source="Base interne GLPI")
            refused = "Identifiant ou mot de passe incorrect" in page.inner_text("body") and "central.php" not in page.url
            check("Web", f"compte par défaut {user}/{pw} refusé", refused)
    with browser() as ctx:
        page = ctx.new_page()
        admin_login(page)
        check("Web", "connexion admin (Base interne GLPI)", "central.php" in page.url, page.url)
        alerts = [a.inner_text().strip() for a in page.locator("main .alert").all() if a.is_visible()]
        shot(page, "01-admin-accueil")
        check("Web", "aucune alerte de sécurité sur l'accueil", not alerts, "; ".join(a[:80] for a in alerts))
        g = Glpi()
        ldap_id = g.all("AuthLDAP")[0]["id"]
        g.close()
        goto(page, f"/front/authldap.form.php?id={ldap_id}&forcetab=AuthLDAP$1")
        settle(page, 4000)
        shot(page, "02-ldap-test")
        txt = main_text(page)
        check("Web", "test de l'annuaire LDAP réussi", "échoué" not in txt.lower() and txt.lower().count("réussi") >= 3,
              f"{txt.lower().count('réussi')} étapes réussies")


# ---------------------------------------------------------------- Agents et tâches
def agents_taches():
    g = Glpi()
    agents = g.all("Agent")
    names = [a["name"] for a in agents]
    check("Agents", "agent Windows présent", any(n.upper().startswith("WIN-CLIENT-01") for n in names))
    check("Agents", "agent Linux présent", any(n.startswith("deb-client-01") for n in names))
    before = {a["id"]: a.get("last_contact") for a in agents}
    pcs = {a["name"].split("-20")[0]: (a["id"], a["items_id"]) for a in agents}

    with browser() as ctx:
        page = ctx.new_page()
        admin_login(page)
        for name in ("WIN-CLIENT-01", "deb-client-01"):
            aid, pc = pcs[name]
            goto(page, f"/front/computer.form.php?id={pc}")
            page.locator("#update-status").click()
            page.wait_for_timeout(4000)
            status = page.locator("#agent_status").inner_text().strip()
            check("Agents", f"{name} : statut de l'agent", status and status != "Inconnu", status)
            page.locator("#update-inventory").click()
            page.wait_for_timeout(4000)
            shot(page, f"03-agent-{name}")
            resp = page.locator("#inventory_status").inner_text().strip() if page.locator("#inventory_status").count() else ""
            check("Agents", f"{name} : « Demander un inventaire » accepté", "Demandé" in resp, resp)
        page.wait_for_timeout(60000)  # laisser les agents envoyer leur inventaire
    for a in g.all("Agent"):
        if a["id"] in [v[0] for v in pcs.values() if v] and not a["name"].startswith("srv-gsi"):
            check("Agents", f"{a['name'].split('-20')[0]} : inventaire remonté",
                  (a.get("last_contact") or "") > (before.get(a["id"]) or ""), f"dernier contact {a.get('last_contact')}")

    tasks = {t["name"]: t for t in g.all("PluginGlpiinventoryTask")}
    jobs = g.all("PluginGlpiinventoryTaskjob")
    snmp = next((t for n, t in tasks.items() if "SNMP" in n), None)
    disc = next((t for n, t in tasks.items() if "couverte" in n), None)
    for label, t in (("tâche d'inventaire SNMP", snmp), ("tâche de découverte", disc)):
        check("Tâches", f"{label} active", t and t["is_active"], t and t["name"])
        j = [j for j in jobs if t and j["plugin_glpiinventory_tasks_id"] == t["id"]]
        check("Tâches", f"{label} : cible définie", j and all(x.get("targets") not in (None, "", "[]") for x in j),
              j and j[0].get("targets"))
        check("Tâches", f"{label} : agent (acteur) défini", j and all(x.get("actors") not in (None, "", "[]") for x in j),
              j and j[0].get("actors"))
    states = g.all("PluginGlpiinventoryTaskjobstate")
    for label, t in (("SNMP", snmp), ("découverte", disc)):
        ids = [j["id"] for j in jobs if t and j["plugin_glpiinventory_tasks_id"] == t["id"]]
        done = [s for s in states if s["plugin_glpiinventory_taskjobs_id"] in ids and int(s["state"]) == 3]
        check("Tâches", f"exécutions terminées de la tâche {label}", done, f"{len(done)} exécution(s)")
    prn = g.find("Printer", name="PRN-RCV-PROD-01")
    check("Tâches", "l'imprimante a remonté des données SNMP", prn and prn.get("last_inventory_update"),
          prn and f"dernier inventaire {prn.get('last_inventory_update')}, n° {prn.get('serial')}")
    unmanaged = g.all("Unmanaged")
    check("Tâches", "la découverte a trouvé des équipements", len(unmanaged) + (1 if prn else 0) >= 2,
          f"{len(unmanaged)} équipement(s) non géré(s) + imprimante")
    with browser() as ctx:
        page = ctx.new_page()
        admin_login(page)
        goto(page, "/plugins/glpiinventory/front/task.php")
        shot(page, "04-taches")
    g.close()


# ---------------------------------------------------------------- Tickets
def tickets():
    with browser() as ctx:  # user1
        page = ctx.new_page()
        login(page, "julien.favre", PW, source=LDAP)
        menu = [m.strip() for m in page.locator("aside .nav-link .menu-label, aside .nav-link").all_inner_texts() if m.strip()]
        shot(page, "10-user1-accueil")
        check("Tickets", "user1 : menu limité (pas de Parc / Administration / Configuration)",
              not any(x in " ".join(menu) for x in ("Parc", "Administration", "Configuration")), " / ".join(dict.fromkeys(menu)))
        goto(page, tickets_ui.REQUEST_FORM, password=PW)
        page.locator("main button:has-text('Envoyer')").click()
        page.wait_for_timeout(1500)
        req = page.locator("main", has_text="Ce champ est requis").count() and main_text(page).count("Ce champ est requis")
        shot(page, "11-user1-champs-obligatoires")
        check("Tickets", "user1 : catégorie, titre et description obligatoires", req >= 3, f"{req} champ(s) requis")
        q = tickets_ui.fill_form(page, tickets_ui.REQUEST_FORM, "Gestion des accès informatiques", T_ACCES,
                                 "Bonjour, j'ai besoin d'un accès au logiciel de CAO SolidWorks. Julien Favre, Marketing")
        opts = tickets_ui.category_options(page, q["cat"])
        page.keyboard.press("Escape")
        check("Tickets", "user1 : catégories production et serveurs invisibles",
              "Assistance informatique pour la production" not in opts and "Maintenance des serveurs" not in opts,
              ", ".join(opts))
        page.locator("main button:has-text('Envoyer')").click()
        settle(page, 3000)
    with browser() as ctx:  # user2
        page = ctx.new_page()
        login(page, "luca.ferrari", PW, source=LDAP)
        tickets_ui.fill_form(page, tickets_ui.INCIDENT_FORM, "Assistance informatique pour la production", T_PROD,
                             "Le poste de pilotage de la ligne 3 est figé, la production est arrêtée.")
        page.locator("main button:has-text('Envoyer')").click()
        settle(page, 3000)
    with browser() as ctx:  # informaticien
        page = ctx.new_page()
        login(page, "nicolas.jeanneret", PW, source=LDAP)
        tickets_ui.fill_form(page, tickets_ui.INCIDENT_FORM, "Maintenance des serveurs", T_SRV,
                             "La partition /var de SRV-LIN1-01 est remplie à 85 %.")
        page.locator("main button:has-text('Envoyer')").click()
        settle(page, 3000)

    g = Glpi()
    ids = {t["name"]: t["id"] for t in g.all("Ticket") if t["name"].endswith(SUFFIX)}
    check("Tickets", "les 3 tickets sont créés", all(t in ids for t in (T_ACCES, T_PROD, T_SRV)), str(ids))

    with browser() as ctx:  # responsable
        page = ctx.new_page()
        login(page, "claire.dubois", PW, source=LDAP)
        shot(page, "12-responsable-accueil")
        check("Tickets", "responsable : la demande d'accès est sur sa page d'accueil", T_ACCES in main_text(page))
        goto(page, f"/front/ticket.form.php?id={ids[T_ACCES]}", password=PW)
        resol_ui.last_editor(page, "Accord : accès validé. Claire Dubois")
        page.locator("main button:has-text('Approuver')").first.click()
        settle(page, 3000)
    val = g.call("GET", f"Ticket/{ids[T_ACCES]}/TicketValidation") or []
    check("Tickets", "responsable : demande approuvée", val and int(val[-1]["status"]) == 3)

    with browser() as ctx:  # helpdesker
        page = ctx.new_page()
        login(page, "kevin.morel", PW, source=LDAP)
        goto(page, "/front/ticket.php", password=PW)
        shot(page, "13-helpdesker-liste")
        txt = main_text(page)
        check("Tickets", "helpdesker : les 3 tickets sont dans sa liste", all(t in txt for t in (T_ACCES, T_PROD, T_SRV)))
        prio = g.call("GET", f"Ticket/{ids[T_PROD]}")["priority"]
        check("Tickets", "ticket production : priorité au maximum", int(prio) >= 5, f"priorité {prio} (5 = très haute, 6 = majeure)")
        resol_ui.solve(page, ids[T_PROD], "14-helpdesker-production", "Poste redémarré, la ligne 3 tourne à nouveau.")
        resol_ui.solve(page, ids[T_ACCES], "15-helpdesker-acces", "Licence SolidWorks attribuée et logiciel installé.")
    for title in (T_PROD, T_ACCES):
        st = int(g.call("GET", f"Ticket/{ids[title]}")["status"])
        check("Tickets", f"« {title} » résolu", st in (5, 6), f"statut {st}")
    g.close()
    return ids


# ---------------------------------------------------------------- Admin
def admin():
    with browser() as ctx:
        page = ctx.new_page()
        admin_login(page)
        goto(page, "/front/holiday.php")
        shot(page, "20-periodes-fermeture")
        txt = main_text(page)
        for h in ("Pâques", "Noël", "Nouvel-an"):
            check("Admin", f"période de fermeture « {h} »", h in txt)


def purge(ids):
    g = Glpi()
    for tid in ids.values():
        g.call("DELETE", f"Ticket/{tid}", params={"force_purge": 1})
    g.close()
    print(f"  tickets de répétition purgés : {sorted(ids.values())}")


def main():
    print(f"Répétition du POC – {datetime.datetime.now():%d.%m.%Y %H:%M} – captures : {OUT}")
    ids = {}
    try:
        for step in (console, interface_web, agents_taches):
            step()
        ids = tickets()
        admin()
    finally:
        if ids and "--garder" not in sys.argv:
            purge(ids)
    ko = [r for r in RESULTS if not r[2]]
    report = OUT / "bilan.md"
    lines = [f"# Répétition du POC – {datetime.datetime.now():%d.%m.%Y %H:%M}", "",
             f"**{len(RESULTS) - len(ko)} / {len(RESULTS)} contrôles OK**", "", "| Partie | Contrôle | Résultat | Détail |", "|---|---|---|---|"]
    lines += [f"| {s} | {l} | {'OK' if ok else '**ÉCHEC**'} | {d} |" for s, l, ok, d in RESULTS]
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\n{len(RESULTS) - len(ko)} / {len(RESULTS)} contrôles OK – bilan : {report}")
    sys.exit(1 if ko else 0)


if __name__ == "__main__":
    main()

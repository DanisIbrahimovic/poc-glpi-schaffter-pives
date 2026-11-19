"""6.3 – Découverte et inventaire SNMP, étapes 2 à 4 de l'énoncé, dans l'interface web (captures snmp-*.png) :
  2. activer les modules (Découverte réseau, Inventaire réseau) pour l'agent de srv-gsi-01
  3. plage IP à découvrir
  4. identifiants SNMP (communauté v2c) liés à la plage
Usage : python -I glpi/ui/07_snmp_setup.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from glpiui import SECRETS, admin_login, browser, goto, select2, settle, shot  # noqa: E402

P = "/plugins/glpiinventory/front"
PANE = "[data-glpi-tab-content].active"
COMMUNITY = SECRETS["snmp"]["community"]
CRED_NAME = "SNMP v2c - labo Schaffter Pives"
RANGE_NAME = "LAN labo 10.10.10.0/24"


def set_range(page, start, end):
    """Le formulaire recopie chaque octet de début dans la fin : on saisit tous les débuts, puis toutes les fins."""
    for i, a in enumerate(start.split(".")):
        page.fill(f"main input[name='ip_start{i}']", a)
    for i, b in enumerate(end.split(".")):
        page.fill(f"main input[name='ip_end{i}']", "")
        page.fill(f"main input[name='ip_end{i}']", b)


def tab(page, label, ms=2500):
    page.locator(f".nav-link:has-text('{label}') >> visible=true").first.click()
    settle(page, ms)


def main():
    with browser() as ctx:
        page = ctx.new_page()
        admin_login(page)

        goto(page, P + "/menu.php")
        shot(page, "snmp-00-menu-glpi-inventory", full=True)

        # --- 1. Agent en service (vérifié côté serveur) : liste des agents
        goto(page, "/front/agent.php")
        shot(page, "snmp-01-agents", full=True)

        # --- 2. Modules : découverte et inventaire réseau désactivés par défaut,
        #        activés uniquement pour l'agent de srv-gsi-01 (exception)
        goto(page, P + "/config.form.php")
        tab(page, "Modules des agents")
        shot(page, "snmp-02a-modules-avant", full=True)
        for mod in ("networkdiscovery", "networkinventory"):
            box = page.locator(f"{PANE} input[type=checkbox][name='{mod}_is_active']")
            if box.is_checked():
                box.uncheck()
            sel = page.locator(f"{PANE} select[name='{mod}_exceptions[]']")
            if "srv-gsi-01" not in " ".join(sel.locator("option:checked").all_inner_texts()):
                select2(page, f"{mod}_exceptions[]", "srv-gsi-01", scope=PANE)
        shot(page, "snmp-02b-modules-srv-gsi-01", full=True)
        with page.expect_navigation():
            page.locator(f"{PANE} button[name='update_exceptions']").click()
        settle(page, 2000)
        tab(page, "Modules des agents")
        shot(page, "snmp-02c-modules-enregistres", full=True)

        # --- 4 (avant 3 : la plage IP référence l'identifiant). Administration > Inventaire > Identifiants SNMP
        goto(page, "/front/snmpcredential.php")
        if not page.locator(f"main a:text-is('{CRED_NAME}')").count():
            goto(page, "/front/snmpcredential.form.php")
            page.fill("main input[name='name']", CRED_NAME)
            select2(page, "snmpversion", "2c")
            page.fill("main input[name='community']", COMMUNITY)
            shot(page, "snmp-04a-identifiant-snmp", full=True)
            with page.expect_navigation():
                page.locator("main button[name='add']").click()
            settle(page, 1500)
        goto(page, "/front/snmpcredential.php")
        shot(page, "snmp-04b-identifiants-liste", full=True)

        # --- 3. Plage IP (plugin > Réseau > Plages IP)
        goto(page, P + "/iprange.php")
        if not page.locator(f"main a:text-is('{RANGE_NAME}')").count():
            goto(page, P + "/iprange.form.php")
            page.fill("main input[name='name']", RANGE_NAME)
            set_range(page, "10.10.10.1", "10.10.10.254")
            shot(page, "snmp-03a-plage-ip", full=True)
            with page.expect_navigation():
                page.locator("main button[name='add']").click()
            settle(page, 1500)
        goto(page, P + "/iprange.php")
        page.locator(f"main a:text-is('{RANGE_NAME}')").first.click()
        settle(page, 2000)
        # Onglet d'association plage <-> identifiants SNMP
        tab(page, "SNMP")
        if COMMUNITY and not page.locator(f"{PANE} :text('{CRED_NAME}')").count():
            select2(page, "snmpcredentials_id", CRED_NAME, scope=PANE)
            with page.expect_navigation():
                page.locator(f"{PANE} button[type=submit], {PANE} input[type=submit]").first.click()
            settle(page, 1500)
            tab(page, "SNMP")
        shot(page, "snmp-03b-plage-ip-identifiant", full=True)


if __name__ == "__main__":
    main()

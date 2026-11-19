"""6.3 – Étapes 5 à 7 : tâches, import des actifs découverts, inventaire SNMP (captures snmp-05..09).
- Parc > Actifs non gérés : la passerelle 10.10.10.2 (trouvée sans SNMP) est convertie en Matériel réseau
- captures des tâches, de leurs jobs et exécutions, de l'état des découvertes et de l'imprimante inventoriée
Usage : python -I glpi/ui/08_snmp_import_captures.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from glpiui import URL, admin_login, browser, goto, select2, settle, shot  # noqa: E402

P = "/plugins/glpiinventory/front"


def tab(page, label, ms=2500):
    t = page.locator(".nav-link >> visible=true", has_text=label)
    if t.count():
        t.first.click()
        settle(page, ms)
    else:
        print("  onglet introuvable :", label)


def open_from_list(page, listpath, text):
    goto(page, listpath)
    href = page.locator("main table tbody a", has_text=text).first.get_attribute("href")
    page.goto(URL + href if href.startswith("/") else href)
    settle(page, 2000)


def main():
    with browser() as ctx:
        page = ctx.new_page()
        admin_login(page)

        # 5. Tâches : liste, configuration du job (cibles/acteurs), exécutions
        goto(page, P + "/task.php")
        shot(page, "snmp-05a-taches", full=True)
        for task, prefix in (("Découverte réseau", "snmp-05"), ("Inventaire réseau SNMP", "snmp-07")):
            open_from_list(page, P + "/task.php", task)
            shot(page, f"{prefix}b-tache", full=True)
            tab(page, "Configuration du job")
            shot(page, f"{prefix}c-job-cibles-acteurs", full=True)
            tab(page, "Exécutions des jobs", 3500)
            shot(page, f"{prefix}d-executions", full=True)
        goto(page, P + "/statediscovery.php")
        shot(page, "snmp-05e-etat-decouvertes", full=True)

        # 6. Import : actifs non gérés -> conversion de la passerelle en matériel réseau
        goto(page, "/front/unmanaged.php")
        shot(page, "snmp-06a-actifs-non-geres", full=True)
        row = page.locator("main table tbody tr", has_text="10.10.10.2")
        if row.count():
            row.first.locator("input[type=checkbox]").check()
            page.locator("main button:has-text('Actions'), main a:has-text('Actions')").first.click()
            settle(page, 1500)
            page.locator(".modal.show select").first.select_option(label="Convertir")
            settle(page, 1500)
            modal_selects = page.locator(".modal.show select[name]")
            print("  champs de conversion :", [s.get_attribute("name") for s in modal_selects.all()])
            for s in modal_selects.all():
                name = s.get_attribute("name")
                if name and name != "massiveaction" and "itemtype" in name:
                    select2(page, name, "Matériel réseau", scope=".modal.show")
            shot(page, "snmp-06b-convertir-en-materiel-reseau")
            page.locator(".modal.show button[type=submit], .modal.show input[type=submit]").last.click()
            settle(page, 3000)
            shot(page, "snmp-06c-conversion-resultat", full=True)
        goto(page, "/front/networkequipment.php")
        shot(page, "snmp-06d-materiels-reseau", full=True)

        # 7. Résultat de l'inventaire SNMP : fiche de l'imprimante
        open_from_list(page, "/front/printer.php", "PRN-RCV-PROD-01")
        shot(page, "snmp-08a-imprimante-fiche", full=True)
        for label, name in (("Ports réseau", "snmp-08b-imprimante-ports"),
                            ("Cartouches", "snmp-08c-imprimante-cartouches"),
                            ("Compteurs", "snmp-08d-imprimante-compteurs"),
                            ("Informations d'import", "snmp-08e-imprimante-informations-import")):
            tab(page, label)
            shot(page, name, full=True)
        goto(page, P + "/stateinventory.php")
        shot(page, "snmp-09-etat-inventaire-reseau", full=True)


if __name__ == "__main__":
    main()

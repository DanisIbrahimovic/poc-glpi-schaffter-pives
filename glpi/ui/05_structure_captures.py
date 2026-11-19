"""Captures du rapport : entités, lieux, habilitations, intitulés, CI saisis, gabarit, visibilité par département.
Usage : python -I glpi/ui/05_structure_captures.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from glpiui import SECRETS, admin_login, browser, goto, login, settle, shot  # noqa: E402

LDAP_SOURCE = "SRV-LIN1-01 - OpenLDAP Schaffter Pives"


def tab(page, label, ms=2000):
    t = page.locator(f".nav-link:has-text('{label}') >> visible=true")
    if t.count():
        t.first.click()
        settle(page, ms)
    else:
        print("  onglet introuvable :", label)


def item_id(page, listpath, name):
    goto(page, listpath)
    link = page.locator(f"main a:text-is('{name}')")
    href = link.first.get_attribute("href")
    return href


def main():
    with browser() as ctx:
        page = ctx.new_page()
        admin_login(page)
        for path, name in [
            ("/front/entity.php", "entites-01-arborescence"),
            ("/front/location.php", "lieux-01-liste"),
            ("/front/ruleright.php", "habilitations-01-regles"),
            ("/front/computertype.php", "intitules-01-types-ordinateurs"),
            ("/front/state.php", "intitules-02-statuts"),
            ("/front/supplier.php", "intitules-03-fournisseurs"),
            ("/front/computer.php", "ci-01-ordinateurs"),
            ("/front/printer.php", "ci-02-imprimantes"),
            ("/front/networkequipment.php", "ci-03-materiels-reseau"),
            ("/front/software.php", "ci-04-logiciels"),
            ("/front/contract.php", "ci-05-contrats"),
        ]:
            goto(page, path)
            shot(page, name, full=True)

        # Une règle d'habilitation en détail
        goto(page, "/front/ruleright.php")
        page.locator("main a:has-text('Responsable Marketing')").first.click()
        settle(page, 2000)
        shot(page, "habilitations-02-regle-responsable-marketing", full=True)

        # Fiche du PC de production : général, gestion (infos financières), contrats
        href = item_id(page, "/front/computer.php", "PC-RCV-PROD-001")
        page.goto("https://srv-gsi-01.schaffter.lan" + href if href.startswith("/") else href)
        settle(page, 2000)
        shot(page, "ci-06-pc-rcv-prod-001-general", full=True)
        tab(page, "Gestion")
        shot(page, "ci-07-pc-rcv-prod-001-financier", full=True)
        tab(page, "Contrats")
        shot(page, "ci-08-pc-rcv-prod-001-contrat", full=True)

        # Switch : ports et liaison
        href = item_id(page, "/front/networkequipment.php", "SW-LSN-01")
        page.goto("https://srv-gsi-01.schaffter.lan" + href if href.startswith("/") else href)
        settle(page, 2000)
        tab(page, "Ports réseau", 3000)
        shot(page, "ci-09-sw-lsn-01-ports", full=True)

        # Gabarit : numéro d'inventaire proposé automatiquement
        goto(page, "/front/setup.templates.php?itemtype=Computer&add=1")
        settle(page, 1500)
        shot(page, "ci-10-choix-gabarit", full=True)
        tpl = page.locator("main a:has-text('Poste de travail Schaffter Pives')")
        if tpl.count():
            tpl.first.click()
            settle(page, 2500)
            val = page.locator("input[name='otherserial']").first.input_value()
            print("  n° d'inventaire proposé par le gabarit :", val)
            shot(page, "ci-11-gabarit-numero-auto", full=True)

    # Visibilité : la directrice Marketing (Observer) ne voit que les actifs du Marketing
    with browser() as ctx:
        page = ctx.new_page()
        login(page, "claire.dubois", SECRETS["ldap"]["users"]["claire.dubois"], source=LDAP_SOURCE)
        print("  claire.dubois arrive sur :", page.url)
        shot(page, "habilitations-03-claire-dubois-accueil")
        goto(page, "/front/computer.php", password=SECRETS["ldap"]["users"]["claire.dubois"])
        shot(page, "habilitations-04-claire-dubois-ordinateurs", full=True)
        print("  ordinateurs visibles :", [t for t in page.locator("main table tbody a").all_inner_texts() if t.strip()][:10])


if __name__ == "__main__":
    main()

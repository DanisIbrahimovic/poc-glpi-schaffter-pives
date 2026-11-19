"""7.7 Tests du helpdesk avec les comptes LDAP réels (captures test-*.png). Partie interface :
  T1 employé Production : incident Matériel > Poste de travail -> Support N1 + SLA Production
  T2 employée RH : demande Gestion des accès > Mot de passe -> Support N2 + SLA Standard
  T5 le demandeur REFUSE la solution -> ticket rouvert
  T8 visibilité : directrice Marketing (ses tickets/actifs) ; employé Self-Service (ses propres tickets)
Les tests T3 (priorité Majeure), T6 (fermeture auto) et T7 (escalade) sont faits par 13_tests_helpdesk_serveur.sh.
Usage : python -I glpi/ui/12_tests_helpdesk.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import importlib.util  # noqa: E402

from glpiui import browser, goto, login, settle, shot  # noqa: E402

spec = importlib.util.spec_from_file_location("poc", Path(__file__).parent / "10_poc_tickets.py")
poc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(poc)
LDAP, PW = poc.LDAP, poc.PW


def main():
    with browser() as ctx:  # T1
        page = ctx.new_page()
        login(page, "luca.ferrari", PW, source=LDAP)
        poc.fill_form(page, poc.INCIDENT_FORM, "Poste de travail", "Écran du poste PC-RCV-PROD-001 qui clignote",
                      "L'écran du poste de l'atelier A clignote par intermittence depuis hier.")
        poc.submit(page, "test-t1-production-poste-de-travail")

    with browser() as ctx:  # T2
        page = ctx.new_page()
        login(page, "celine.monnier", PW, source=LDAP)
        poc.fill_form(page, poc.REQUEST_FORM, "Mot de passe", "Mot de passe oublié pour le logiciel de paie",
                      "Je n'arrive plus à me connecter au logiciel de paie, merci de réinitialiser mon mot de passe.")
        poc.submit(page, "test-t2-rh-mot-de-passe")

    with browser() as ctx:  # T5 + T8 (employé)
        page = ctx.new_page()
        login(page, "julien.favre", PW, source=LDAP)
        tid = poc_ticket_id(page, "Accès au logiciel de CAO SolidWorks")
        goto(page, f"/front/ticket.form.php?id={tid}", password=PW)
        shot(page, "test-t5-a-solution-proposee", full=True)
        page.evaluate("() => { const eds = tinymce.get(); const ed = eds[eds.length - 1];"
                      " ed.setContent('Le logiciel démarre mais la licence indique « expirée ».'); ed.save(); }")
        page.locator("main button[name='add_reopen']").first.click()
        settle(page, 3000)
        shot(page, "test-t5-b-solution-refusee-ticket-rouvert", full=True)
        goto(page, "/front/ticket.php", password=PW)
        shot(page, "test-t8-a-employe-ses-tickets", full=True)
        print("  julien voit :", [t for t in page.locator("main table tbody a").all_inner_texts() if t.strip()])

    with browser() as ctx:  # T8 (directrice)
        page = ctx.new_page()
        login(page, "claire.dubois", PW, source=LDAP)
        goto(page, "/front/ticket.php", password=PW)
        shot(page, "test-t8-b-directrice-tickets-marketing", full=True)
        print("  claire voit (tickets) :", [t for t in page.locator("main table tbody a").all_inner_texts() if t.strip()])
        goto(page, "/front/computer.php", password=PW)
        shot(page, "test-t8-c-directrice-actifs-marketing", full=True)


def poc_ticket_id(page, title):
    goto(page, "/front/ticket.php", password=PW)
    href = page.locator("main table tbody a", has_text=title).first.get_attribute("href")
    return int(href.split("id=")[1].split("&")[0])


if __name__ == "__main__":
    main()

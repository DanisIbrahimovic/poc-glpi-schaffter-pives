"""Scénario du POC, suite : le responsable valide la demande d'accès, le helpdesker traite les tickets,
l'admin contrôle les périodes de fermeture du calendrier.  Captures : poc-tickets-1x-*.png
Usage : python -I glpi/ui/11_poc_validation_resolution.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from glpiui import SECRETS, admin_login, browser, goto, login, settle, shot  # noqa: E402

LDAP = "SRV-LIN1-01 - OpenLDAP Schaffter Pives"
PW = SECRETS["ldap"]["users"]["julien.favre"]  # mot de passe commun des comptes de démonstration


def ticket_id(page, title):
    goto(page, "/front/ticket.php", password=PW)
    href = page.locator("main table tbody a", has_text=title).first.get_attribute("href")
    return int(href.split("id=")[1].split("&")[0])


def last_editor(page, text):
    page.evaluate("(txt) => { const eds = tinymce.get(); const ed = eds[eds.length - 1]; ed.setContent(txt); ed.save(); }", text)


def solve(page, tid, prefix, text):
    goto(page, f"/front/ticket.form.php?id={tid}", password=PW)
    shot(page, f"{prefix}-a-ticket", full=True)
    page.locator("main .btn-group:has(button:has-text('Répondre')) .dropdown-toggle").first.click()
    page.wait_for_timeout(800)
    page.locator(".dropdown-menu.show", has_text="Ajouter une solution").get_by_text("Ajouter une solution").click()
    page.wait_for_timeout(2000)
    last_editor(page, text)
    shot(page, f"{prefix}-b-solution", full=True)
    page.locator("main form:has(input[name='itemtype'][value='Ticket']) button[name='add']:visible").last.click()
    settle(page, 3000)
    shot(page, f"{prefix}-c-resolu", full=True)


def main():
    # --- Responsable : la demande d'accès est sur sa page d'accueil -> Approuver
    with browser() as ctx:
        page = ctx.new_page()
        login(page, "claire.dubois", PW, source=LDAP)
        shot(page, "poc-tickets-10-responsable-accueil-a-valider", full=True)
        tid = ticket_id(page, "Accès au logiciel de CAO SolidWorks")
        goto(page, f"/front/ticket.form.php?id={tid}", password=PW)
        shot(page, "poc-tickets-11-responsable-ticket-validation", full=True)
        last_editor(page, "Accord : accès SolidWorks validé pour la campagne Marketing. Claire Dubois")
        page.locator("main button:has-text('Approuver')").first.click()
        settle(page, 3000)
        shot(page, "poc-tickets-12-responsable-approuve", full=True)

    # --- Helpdesker : 3 tickets dans sa liste, priorité max pour la production, résolution
    with browser() as ctx:
        page = ctx.new_page()
        login(page, "kevin.morel", PW, source=LDAP)
        goto(page, "/front/ticket.php", password=PW)
        shot(page, "poc-tickets-13-helpdesker-liste", full=True)
        print("  tickets visibles :", [t for t in page.locator("main table tbody a").all_inner_texts() if t.strip()][:12])
        solve(page, ticket_id(page, "Poste de l'atelier B bloqué"), "poc-tickets-14-helpdesker-production",
              "Poste redémarré, mise à jour graphique défaillante désinstallée. La ligne 3 a redémarré à 10:15.")
        solve(page, ticket_id(page, "Accès au logiciel de CAO SolidWorks"), "poc-tickets-15-helpdesker-acces",
              "Licence SolidWorks attribuée à julien.favre et logiciel installé sur MAC-LSN-MKT-001.")
        goto(page, "/front/ticket.php", password=PW)
        shot(page, "poc-tickets-16-helpdesker-liste-apres", full=True)

    # --- Admin : périodes de fermeture du calendrier
    with browser() as ctx:
        page = ctx.new_page()
        admin_login(page)
        goto(page, "/front/holiday.php")
        shot(page, "poc-tickets-17-periodes-fermeture", full=True)
        goto(page, "/front/calendar.php")
        page.locator("main table tbody a", has_text="Horaires Schaffter Pives").first.click()
        settle(page, 2000)
        shot(page, "helpdesk-calendrier", full=True)


if __name__ == "__main__":
    main()

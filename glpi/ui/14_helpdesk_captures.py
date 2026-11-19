"""Captures du chapitre Helpdesk (configuration) et des résultats des tests T3/T6/T7.
Usage : python -I glpi/ui/14_helpdesk_captures.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from glpiui import URL, admin_login, browser, goto, settle, shot  # noqa: E402


def tab(page, label, ms=2500):
    t = page.locator(".nav-link >> visible=true", has_text=label)
    if t.count():
        t.first.click()
        settle(page, ms)
    else:
        print("  onglet introuvable :", label)


def open_item(page, listpath, text):
    # recherche sur le nom (champ 1) : évite la pagination des listes (15 lignes par page)
    from urllib.parse import quote
    goto(page, f"{listpath}?criteria[0][field]=1&criteria[0][searchtype]=contains&criteria[0][value]={quote(text)}")
    href = page.locator("main table tbody a", has_text=text).first.get_attribute("href")
    page.goto(URL + href if href.startswith("/") else href)
    settle(page, 2000)


def main():
    with browser() as ctx:
        page = ctx.new_page()
        admin_login(page)
        for path, name in [
            ("/front/group.php", "helpdesk-01-groupes"),
            ("/front/itilcategory.php", "helpdesk-02-categories"),
            ("/front/tickettemplate.php", "helpdesk-03-gabarits"),
            ("/front/slm.php", "helpdesk-05-niveaux-de-service"),
            ("/front/ruleticket.php", "helpdesk-07-regles-metier"),
            ("/front/form/form.php", "helpdesk-09-formulaires"),
            ("/front/crontask.php", "helpdesk-11-actions-automatiques"),
        ]:
            goto(page, path)
            shot(page, name, full=True)

        open_item(page, "/front/group.php", "Support N2")
        tab(page, "Utilisateurs")
        shot(page, "helpdesk-01b-groupe-n2-membres", full=True)

        open_item(page, "/front/tickettemplate.php", "Gabarit Incident")
        tab(page, "Champs obligatoires")
        shot(page, "helpdesk-03b-gabarit-incident-obligatoires", full=True)
        tab(page, "Champs prédéfinis")
        shot(page, "helpdesk-03c-gabarit-incident-predefinis", full=True)

        goto(page, "/front/entity.form.php?id=0")
        tab(page, "Assistance", 3000)
        shot(page, "helpdesk-04-entite-racine-assistance", full=True)

        open_item(page, "/front/slm.php", "Contrat de service")
        tab(page, "SLA")
        shot(page, "helpdesk-05b-sla", full=True)
        open_item(page, "/front/sla.php", "Standard - résolution")
        tab(page, "Escalade")
        shot(page, "helpdesk-06-escalade-standard", full=True)

        open_item(page, "/front/ruleticket.php", "7. Validation")
        shot(page, "helpdesk-08-regle-validation", full=True)

        open_item(page, "/front/form/form.php", "Request a service")
        settle(page, 3000)
        shot(page, "helpdesk-10-formulaire-demande-editeur", full=True)

        # Résultats des tests serveur
        for tid, name in ((9, "test-t3-priorite-majeure-sla-urgent"), (5, "test-t6-ferme-automatiquement"),
                          (7, "test-t7-escalade-groupe-n2")):
            goto(page, f"/front/ticket.form.php?id={tid}")
            shot(page, name + "-a", full=True)  # le SLA figure dans le panneau « Niveaux de services » de la fiche


if __name__ == "__main__":
    main()

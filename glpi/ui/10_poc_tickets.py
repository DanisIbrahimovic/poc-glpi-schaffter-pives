"""Scénario du POC (contexte/poc-deroulement-evaluation.txt), partie « Gestion des tickets » – création des 3 tickets.
  user1 (julien.favre)            : demande « Gestion des accès informatiques » (accès à un programme)
  user2 (luca.ferrari)            : incident « Assistance informatique pour la production »
  informaticien (nicolas.jeanneret): incident « Maintenance des serveurs »
Captures : poc-tickets-*.png
Usage : python -I glpi/ui/10_poc_tickets.py
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from glpiui import SECRETS, browser, goto, login, settle, shot  # noqa: E402

LDAP = "SRV-LIN1-01 - OpenLDAP Schaffter Pives"
PW = SECRETS["ldap"]["users"]["julien.favre"]  # mot de passe commun des comptes de démonstration
INCIDENT_FORM, REQUEST_FORM = "/Form/Render/1", "/Form/Render/2"


def pick_select2(page, select_name, label):
    """Ouvre la liste select2 et clique l'option dont le texte (sans les » de l'arbre) vaut exactement label."""
    sel = page.locator(f"main select[name='{select_name}']").first
    sel.locator("xpath=following-sibling::span[contains(@class,'select2')][1]").click()
    page.wait_for_timeout(1500)
    opts = page.locator(".select2-container--open .select2-results__option[role='option']")
    for i in range(opts.count()):
        txt = re.sub(r"^[\s»\xa0]+", "", opts.nth(i).inner_text().strip())
        if txt == label:
            opts.nth(i).click()
            page.wait_for_timeout(500)
            return
    raise RuntimeError(f"Option introuvable : {label}")


def category_options(page, select_name):
    sel = page.locator(f"main select[name='{select_name}']").first
    sel.locator("xpath=following-sibling::span[contains(@class,'select2')][1]").click()
    page.wait_for_timeout(1500)
    opts = [re.sub(r"^[\s»\xa0]+", "", t.strip()) for t in
            page.locator(".select2-container--open .select2-results__option[role='option']").all_inner_texts()]
    return opts


def fill_form(page, form, category, title, description):
    goto(page, form, password=PW)
    q = {"cat": None, "title": None, "desc": None}
    for el in page.locator("main [name^='answers_']").all():
        n = el.get_attribute("name")
        if n.endswith("[items_ids]") and q["cat"] is None and "ITILCategory" in (
                page.locator(f"main input[name='{n.split('[')[0]}[itemtype]']").first.input_value()):
            q["cat"] = n
        elif el.evaluate("e => e.tagName") == "INPUT" and el.get_attribute("type") == "text":
            q["title"] = n
        elif el.evaluate("e => e.tagName") == "TEXTAREA":
            q["desc"] = el.get_attribute("id")
    pick_select2(page, q["cat"], category)
    page.fill(f"main input[name='{q['title']}']", title)
    page.evaluate("([id, txt]) => { const ed = tinymce.get(id); ed.setContent(txt); ed.save(); }", [q["desc"], description])
    return q


def submit(page, prefix):
    shot(page, f"{prefix}-a-formulaire", full=True)
    page.locator("main button:has-text('Envoyer')").click()
    settle(page, 3000)
    shot(page, f"{prefix}-b-envoye", full=True)
    print("  ", prefix, "->", page.url, [t.strip() for t in page.locator("main").inner_text().split("\n") if t.strip()][:3])


def main():
    # --- user1 : vérifications + demande d'accès
    with browser() as ctx:
        page = ctx.new_page()
        login(page, "julien.favre", PW, source=LDAP)
        shot(page, "poc-tickets-01-user1-accueil")
        goto(page, REQUEST_FORM, password=PW)
        page.locator("main button:has-text('Envoyer')").click()
        page.wait_for_timeout(1500)
        shot(page, "poc-tickets-02-user1-champs-obligatoires", full=True)
        q = fill_form(page, REQUEST_FORM, "Gestion des accès informatiques", "Accès au logiciel de CAO SolidWorks",
                      "Bonjour, j'ai besoin d'un accès au logiciel de CAO SolidWorks pour préparer les visuels "
                      "de la prochaine campagne. Merci. Julien Favre, Marketing")
        opts = category_options(page, q["cat"])
        print("  catégories visibles par user1 :", opts)
        shot(page, "poc-tickets-03-user1-categories-visibles", full=True)
        page.keyboard.press("Escape")
        assert "Assistance informatique pour la production" not in opts and "Maintenance des serveurs" not in opts
        submit(page, "poc-tickets-04-user1-demande-acces")

    # --- user2 : incident production
    with browser() as ctx:
        page = ctx.new_page()
        login(page, "luca.ferrari", PW, source=LDAP)
        fill_form(page, INCIDENT_FORM, "Assistance informatique pour la production",
                  "Poste de l'atelier B bloqué",
                  "Le poste de pilotage de la ligne 3 (atelier B) est figé depuis ce matin, la production est arrêtée.")
        submit(page, "poc-tickets-05-user2-incident-production")

    # --- informaticien (non helpdesker) : incident serveurs
    with browser() as ctx:
        page = ctx.new_page()
        login(page, "nicolas.jeanneret", PW, source=LDAP)
        fill_form(page, INCIDENT_FORM, "Maintenance des serveurs", "Espace disque faible sur SRV-LIN1-01",
                  "La partition /var de SRV-LIN1-01 est remplie à 85 %. Merci de planifier un agrandissement du disque.")
        submit(page, "poc-tickets-06-informaticien-incident-serveurs")


if __name__ == "__main__":
    main()

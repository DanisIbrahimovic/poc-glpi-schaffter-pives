"""5.1 (suite) – Réglages de l'annuaire LDAP dans l'interface web : StartTLS, champs, groupes (memberOf), test.
Usage : python -I glpi/ui/02_ldap_configure.py [id_annuaire]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from glpiui import admin_login, browser, goto, settle, shot  # noqa: E402

LDAP_ID = sys.argv[1] if len(sys.argv) > 1 else "1"


def open_tab(page, label):
    page.locator(f".nav-link:has-text('{label}') >> visible=true").first.click()
    settle(page, 1800)
    return page.locator(".tab-pane.active")


def save(pane, page):
    pane.locator("button[name='update']").first.click()
    settle(page, 1500)


def main():
    with browser() as ctx:
        page = ctx.new_page()
        admin_login(page)
        form = f"/front/authldap.form.php?id={LDAP_ID}"

        # 1. StartTLS (onglet Informations avancées)
        goto(page, form)
        pane = open_tab(page, "Informations avancées")
        pane.locator("select[name='use_tls']").select_option("1")
        print("Versions TLS proposées :", pane.locator("select[name='tls_version'] option").all_inner_texts())
        shot(page, "ldap-05-starttls", full=True)
        save(pane, page)

        # 2. Correspondance des champs utilisateurs
        goto(page, form)
        pane = open_tab(page, "Utilisateurs")
        pane.locator("input[name='title_field']").fill("title")
        pane.locator("input[name='comment_field']").fill("departmentnumber")
        shot(page, "ldap-06-champs-utilisateurs", full=True)
        save(pane, page)

        # 3. Groupes : recherche par l'attribut memberOf des utilisateurs
        goto(page, form)
        pane = open_tab(page, "Groupes")
        sel = pane.locator("select[name='group_search_type']")
        print("Types de recherche :", sel.locator("option").all_inner_texts())
        sel.select_option(label="Dans les utilisateurs")
        pane.locator("input[name='group_field']").fill("memberof")
        pane.locator("textarea[name='group_condition']").fill("(objectClass=groupOfNames)")
        pane.locator("input[name='group_member_field']").fill("member")
        pane.locator("select[name='use_dn']").select_option("1")
        shot(page, "ldap-07-groupes-memberof", full=True)
        save(pane, page)

        # 4. Test de connexion : l'onglet « Tester » lance le test (TCP, Base DN, URI, bind, recherche)
        goto(page, form)
        open_tab(page, "Tester")
        settle(page, 3000)
        shot(page, "ldap-08-test-reussi")


if __name__ == "__main__":
    main()

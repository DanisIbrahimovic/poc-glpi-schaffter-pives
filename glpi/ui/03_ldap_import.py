"""5.1 (suite) – Import des groupes puis des utilisateurs LDAP depuis l'interface web (actions de masse).
Usage : python -I glpi/ui/03_ldap_import.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from glpiui import admin_login, browser, dump_fields, goto, settle, shot  # noqa: E402


def massive_import(page, prefix):
    """Coche tout, ouvre « Actions », choisit l'action d'import et valide."""
    rows = page.locator("main table tbody input[type=checkbox]")
    print(f"{prefix}: {rows.count()} lignes")
    if not rows.count():
        return 0
    head = page.locator("main table thead input[type=checkbox]")
    if head.count():
        head.first.check()
    else:
        for r in rows.all():
            r.check()
    shot(page, f"{prefix}-a-selection", full=True)
    page.locator("main button:has-text('Actions'), main a:has-text('Actions')").first.click()
    settle(page, 1500)
    modal = page.locator(".modal.show")
    sel = modal.locator("select").first
    opts = sel.locator("option").all_inner_texts()
    print("  actions proposées :", opts)
    imp = [o for o in opts if "mport" in o]
    sel.select_option(label=imp[0])
    settle(page, 1500)
    dump_fields(page, ".modal.show")
    shot(page, f"{prefix}-b-action-importer")
    modal.locator("button[type=submit], input[type=submit]").last.click()
    settle(page, 4000)
    shot(page, f"{prefix}-c-resultat", full=True)
    print("  messages :", [m.strip() for m in page.locator(".toast-body, .alert, main .card-body").all_inner_texts() if m.strip()][:4])
    return rows.count()


def main():
    with browser() as ctx:
        page = ctx.new_page()
        admin_login(page)

        # Groupes : Administration > Groupes > Liaison annuaire LDAP > Importation de nouveaux groupes
        goto(page, "/front/ldap.group.php")
        shot(page, "ldap-09-groupes-liaison-annuaire")
        page.get_by_text("Importation de nouveaux groupes").first.click()
        settle(page, 2000)
        page.locator("main button[name='search'], main input[name='search']").first.click()
        settle(page, 3000)
        shot(page, "ldap-10-groupes-trouves", full=True)
        massive_import(page, "ldap-11-groupes-import")

        # Utilisateurs : Administration > Utilisateurs > Liaison annuaire LDAP > Importation de nouveaux utilisateurs
        goto(page, "/front/ldap.php")
        shot(page, "ldap-12-utilisateurs-liaison-annuaire")
        goto(page, "/front/ldap.import.php?mode=0&action=show")
        page.locator("main button:has-text('Rechercher'), main input[value='Rechercher']").first.click()
        settle(page, 4000)
        shot(page, "ldap-13-utilisateurs-trouves", full=True)
        massive_import(page, "ldap-14-utilisateurs-import")

        goto(page, "/front/user.php")
        shot(page, "ldap-15-liste-utilisateurs", full=True)
        goto(page, "/front/group.php")
        shot(page, "ldap-16-liste-groupes", full=True)


if __name__ == "__main__":
    main()

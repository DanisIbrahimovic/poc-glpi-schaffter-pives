"""6.1 – Activation de l'inventaire (Administration > Inventaire) : étape « activation des agents » de l'objectif 3.
Usage : python -I glpi/ui/06_inventory_enable.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from glpiui import SECRETS, admin_login, browser, goto, select2, settle, shot  # noqa: E402


def main():
    with browser() as ctx:
        page = ctx.new_page()
        admin_login(page)
        goto(page, "/front/inventory.conf.php")
        shot(page, "agents-01-inventaire-desactive")
        box = page.locator("input#enabled_inventory_header")
        if not box.is_checked():
            box.check()
        # Statut par défaut des machines remontées par inventaire : En service
        select2(page, "states_id_default", "En service")
        # Sécurité : les agents doivent s'authentifier (HTTP Basic) pour envoyer leur inventaire
        select2(page, "auth_required", "Authentification basique")
        page.wait_for_timeout(1000); page.locator("input[name='basic_auth_login']:visible").fill(SECRETS["glpi"]["agent_user"])
        page.locator("input[name='basic_auth_password']:visible").fill(SECRETS["glpi"]["agent_password"])
        shot(page, "agents-02-inventaire-active", full=True)
        with page.expect_navigation(timeout=30000):
            page.locator("main button[name='update']:visible").last.click()
        settle(page, 2000)
        print("Après sauvegarde :", page.url, [m.strip() for m in page.locator(".toast-body").all_inner_texts() if m.strip()][:3])
        shot(page, "agents-03-inventaire-sauvegarde")
        goto(page, "/front/inventory.conf.php")
        print("Inventaire activé :", page.locator("input#enabled_inventory_header").is_checked())


if __name__ == "__main__":
    main()

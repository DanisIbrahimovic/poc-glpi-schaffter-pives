"""5.1 (fin) – Test de connexion d'un compte LDAP sur la page de login + refus des comptes par défaut.
Usage : python -I glpi/ui/04_ldap_login_test.py [uid] [prefixe_capture]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from glpiui import SECRETS, URL, browser, login, settle, shot  # noqa: E402

UID = sys.argv[1] if len(sys.argv) > 1 else "julien.favre"
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "ldap-17-login"
LDAP_SOURCE = "SRV-LIN1-01 - OpenLDAP Schaffter Pives"


def main():
    with browser() as ctx:
        page = ctx.new_page()
        page.goto(URL + "/", wait_until="load")
        settle(page)
        print("Sources de connexion :", page.locator("select[name='auth'] option").all_inner_texts())
        page.fill("input[name='login_name']", UID)
        page.fill("input[name='login_password']", "••••••••")
        shot(page, f"{PREFIX}-page-{UID}")
        login(page, UID, SECRETS["ldap"]["users"][UID], source=LDAP_SOURCE)
        print("Après connexion :", page.url)
        shot(page, f"{PREFIX}-ok-{UID}")
        print("Profil / entité :", page.locator("header .user-menu, .navbar .dropdown-toggle").first.inner_text()[:120]
              if page.locator("header .user-menu, .navbar .dropdown-toggle").count() else "?")

    # Les comptes par défaut ne doivent plus fonctionner (déroulé du POC)
    with browser() as ctx:
        page = ctx.new_page()
        for user, pw in (("glpi", "glpi"), ("tech", "tech"), ("normal", "normal"), ("post-only", "postonly")):
            login(page, user, pw, source="Base interne GLPI")
            ok = "central.php" not in page.url and "Helpdesk" not in page.url
            msg = [m.strip() for m in page.locator(".alert, .toast-body, .card-body").all_inner_texts() if m.strip()][:1]
            print(f"  {user}/{pw} : {'REFUSÉ' if ok else 'ACCEPTÉ !'} {msg}")
            if user == "glpi":
                shot(page, "securite-login-glpi-glpi-refuse")
            page.context.clear_cookies()


if __name__ == "__main__":
    main()

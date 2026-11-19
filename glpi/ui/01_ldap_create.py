"""5.1 – Ajout de l'annuaire LDAP SRV-LIN1-01 dans l'interface web de GLPI (exigence de l'énoncé).
Chaque étape est capturée dans docs/images/ldap-XX-*.png pour le chapitre « Déroulement de la connexion du LDAP ».
Usage : python -I glpi/ui/01_ldap_create.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from glpiui import SECRETS, admin_login, browser, goto, settle, shot, URL  # noqa: E402

L = SECRETS["ldap"]
NAME = "SRV-LIN1-01 - OpenLDAP Schaffter Pives"


def main():
    with browser() as ctx:
        page = ctx.new_page()
        page.goto(URL + "/", wait_until="load")
        shot(page, "ldap-00-page-login-avant")
        admin_login(page)

        # Bannière « données de démonstration » des tableaux de bord
        btn = page.locator("text=Désactiver les données de démonstration >> visible=true")
        if btn.count():
            btn.first.click()
            settle(page, 2500)
        shot(page, "glpi-accueil-admin")

        # Configuration > Authentification
        goto(page, "/front/setup.auth.php")
        shot(page, "ldap-01-config-authentification")
        goto(page, "/front/authldap.php")
        shot(page, "ldap-02-liste-annuaires")
        existing = page.get_by_role("link", name=NAME)
        if existing.count():
            print("Annuaire déjà présent, rien à créer")
            return

        goto(page, "/front/authldap.form.php")
        page.fill("input[name='name']", NAME)
        page.select_option("select[name='is_default']", "1")
        page.select_option("select[name='is_active']", "1")
        page.fill("input[name='host']", "srv-lin1-01.schaffter.lan")
        page.fill("input[name='port']", "389")
        page.fill("textarea[name='comment']",
                  "Annuaire OpenLDAP recréé sur SRV-LIN1-01 (LIN1). Connexion StartTLS, compte de service en lecture seule.")
        page.fill("textarea[name='condition']", "(objectClass=inetOrgPerson)")
        page.fill("input[name='basedn']", "dc=schaffter,dc=lan")
        page.select_option("select[name='use_bind']", "1")
        page.fill("input[name='rootdn']", L["glpi_bind_dn"])
        page.fill("input[name='rootdn_passwd']", L["glpi_bind_password"])
        page.fill("input[name='login_field']", "uid")
        page.fill("input[name='sync_field']", "entryuuid")
        shot(page, "ldap-03-formulaire-ajout", full=True)
        page.locator("button[name='add']").click()
        settle(page)
        shot(page, "ldap-04-apres-ajout", full=True)
        print("URL après ajout :", page.url)
        msgs = page.locator(".toast-body, .alert").all_inner_texts()
        print("Messages :", msgs)


if __name__ == "__main__":
    main()

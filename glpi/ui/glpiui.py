"""Outils communs Playwright pour piloter l'interface web de GLPI (captures du rapport).

- Résolution de srv-gsi-01.schaffter.lan -> 10.10.10.20 dans Chromium uniquement (pas de modif du fichier hosts)
- Certificat de la CA du labo non installé sur l'hôte -> ignore_https_errors
- Captures dans docs/images/
"""
import json
from contextlib import contextmanager
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
IMG = ROOT / "docs" / "images"
IMG.mkdir(parents=True, exist_ok=True)
URL = "https://srv-gsi-01.schaffter.lan"
SECRETS = json.loads((ROOT / "secrets" / "secrets.json").read_text(encoding="utf-8-sig"))


@contextmanager
def browser(headless=True):
    with sync_playwright() as p:
        b = p.chromium.launch(headless=headless, args=[
            "--host-resolver-rules=MAP srv-gsi-01.schaffter.lan 10.10.10.20"])
        ctx = b.new_context(ignore_https_errors=True, viewport={"width": 1440, "height": 900},
                            locale="fr-CH")
        try:
            yield ctx
        finally:
            ctx.close()
            b.close()


def shot(page, name, full=False):
    path = IMG / f"{name}.png"
    page.screenshot(path=str(path), full_page=full)
    print("capture :", path.name)
    return path


def login(page, user, password, source=None):
    """Connexion par la page de login. source : texte de l'option de la liste « Source de connexion »."""
    page.goto(URL + "/", wait_until="load")
    page.fill("input[name='login_name']", user)
    page.fill("input[name='login_password']", password)
    if source:
        sel = page.locator("select[name='auth']")
        if sel.count():
            sel.select_option(label=source)
    page.click("button[name='submit'], button[type='submit']")
    # attendre de quitter la page de login (succès) ou un message d'erreur
    try:
        page.wait_for_url(lambda u: "central.php" in u or "/Helpdesk" in u or "helpdesk" in u, timeout=30000)
    except Exception:
        pass
    settle(page)
    return page


def admin_password():
    g = SECRETS["glpi"]
    return g["accounts"][g["superadmin"]]


def admin_login(page):
    return login(page, SECRETS["glpi"]["superadmin"], admin_password(), source="Base interne GLPI")


def goto(page, path, password=None):
    """Ouvre une page GLPI ; si GLPI 12 demande une ré-authentification (pages sensibles), la fait."""
    page.goto(URL + path, wait_until="load")
    settle(page)
    if "/ReAuth/" in page.url:
        page.fill("input[name='user_input']", password or admin_password())
        page.click("button[type='submit']")
        settle(page)
        if "/ReAuth/" in page.url:
            raise RuntimeError("Ré-authentification refusée")
    return page


def dump_fields(page, scope="form"):
    for el in page.locator(f"{scope} input, {scope} select, {scope} textarea").all():
        try:
            info = el.evaluate("e => [e.tagName, e.name, e.type, (e.value||'').slice(0,50), e.id]")
            if info[1]:
                print("   ", info)
        except Exception:
            pass


def settle(page, ms=1200):
    """Attend le chargement puis laisse le temps aux onglets/ajax de GLPI de s'afficher."""
    try:
        page.wait_for_load_state("load", timeout=30000)
    except Exception:
        pass
    page.wait_for_timeout(ms)


def select2(page, name, text, scope="main"):
    """Choisit `text` dans une liste déroulante GLPI (select2, options chargées en ajax)."""
    sel = page.locator(f"{scope} select[name='{name}']").first
    container = sel.locator("xpath=following-sibling::span[contains(@class,'select2')][1]")
    container.click()
    search = page.locator(".select2-container--open .select2-search__field:visible")
    if search.count():
        search.fill(text)
    page.wait_for_timeout(1200)
    opt = page.locator(".select2-container--open .select2-results__option", has_text=text).first
    opt.click()
    page.wait_for_timeout(500)

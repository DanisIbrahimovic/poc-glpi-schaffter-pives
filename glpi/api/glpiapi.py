"""Client minimal de l'API REST (legacy, /apirest.php) de GLPI pour les scripts de configuration du POC.

- Connexion par jeton personnel du super-admin (secrets/secrets.json -> glpi.api_user_token)
- Vérification TLS avec la CA du labo (infra/pki/ca.crt) ; le certificat de srv-gsi-01 contient l'IP en SAN
- ensure() : crée l'objet seulement s'il n'existe pas (scripts relançables)
"""
import json
import ssl
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SECRETS = json.loads((ROOT / "secrets" / "secrets.json").read_text(encoding="utf-8-sig"))
BASE = "https://10.10.10.20/apirest.php"


class GlpiError(Exception):
    pass


class Glpi:
    def __init__(self):
        self.ctx = ssl.create_default_context(cafile=str(ROOT / "infra" / "pki" / "ca.crt"))
        self.session = None
        r = self.call("GET", "initSession", auth={"Authorization": "user_token " + SECRETS["glpi"]["api_user_token"]})
        self.session = r["session_token"]
        # Super-Admin, toute l'arborescence
        self.call("POST", "changeActiveProfile", {"profiles_id": 4})
        self.call("POST", "changeActiveEntities", {"entities_id": 0, "is_recursive": True})

    def call(self, method, path, body=None, auth=None, params=None):
        url = f"{BASE}/{path}"
        if params:
            url += "?" + urllib.parse.urlencode(params, doseq=True)
        headers = {"Content-Type": "application/json"}
        if self.session:
            headers["Session-Token"] = self.session
        if auth:
            headers.update(auth)
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, context=self.ctx, timeout=60) as resp:
                txt = resp.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            raise GlpiError(f"{method} {path} -> {e.code} {e.read().decode('utf-8', 'replace')[:400]}") from None
        return json.loads(txt) if txt.strip() else None

    # --- helpers
    def all(self, itemtype, **params):
        params.setdefault("range", "0-9999")
        params.setdefault("is_deleted", 0)
        r = self.call("GET", itemtype, params=params)
        return r if isinstance(r, list) else []

    def find(self, itemtype, **match):
        """Recherche exacte côté client (searchText est un LIKE côté GLPI)."""
        params = {}
        if "name" in match:
            params["searchText[name]"] = match["name"]
        for it in self.all(itemtype, **params):
            if all(str(it.get(k)) == str(v) for k, v in match.items()):
                return it
        return None

    def add(self, itemtype, fields):
        r = self.call("POST", itemtype, {"input": fields})
        if isinstance(r, list):
            r = r[0]
        if not r.get("id"):
            raise GlpiError(f"Ajout {itemtype} refusé : {r}")
        if itemtype == "Entity":
            # la session ne connaît pas encore la nouvelle entité : on recharge l'arborescence active
            self.call("POST", "changeActiveEntities", {"entities_id": 0, "is_recursive": True})
        return r["id"]

    def update(self, itemtype, id_, fields):
        return self.call("PUT", f"{itemtype}/{id_}", {"input": fields})

    def ensure(self, itemtype, match, extra=None, update=False):
        """Retourne l'id de l'objet correspondant à `match`, le crée (match + extra) s'il n'existe pas."""
        it = self.find(itemtype, **match)
        if it:
            if update and extra:
                self.update(itemtype, it["id"], extra)
            return it["id"]
        id_ = self.add(itemtype, {**match, **(extra or {})})
        print(f"  + {itemtype} {match.get('name', match)} (id {id_})")
        return id_

    def close(self):
        try:
            self.call("GET", "killSession")
        except GlpiError:
            pass

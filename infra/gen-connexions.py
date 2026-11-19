"""Génère secrets/CONNEXIONS-PRIVE.md (fiche des connexions AVEC mots de passe, jamais publiée)
à partir de secrets/secrets.json. Source de l'annexe du PDF et de la fiche demandée avant le POC.
Usage : python -I infra/gen-connexions.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
s = json.loads((ROOT / "secrets" / "secrets.json").read_text(encoding="utf-8-sig"))
g, l = s["glpi"], s["ldap"]
U, PW = s["admin_user"], s["admin_password"]

POC_ROLES = [
    ("user1 – employé hors production", "julien.favre", "Marketing, Self-Service"),
    ("user2 – employé de la production", "luca.ferrari", "Production, Self-Service"),
    ("informaticien (non helpdesker)", "nicolas.jeanneret", "Informatique, Self-Service"),
    ("helpdesker", "kevin.morel", "Technicien (g-techniciens)"),
    ("responsable", "claire.dubois", "Directrice Marketing, valide les demandes de user1"),
    ("responsable informatique (moi)", "resp.info", "Super-Admin via LDAP"),
]

out = [
    "# Connexions du labo – PRIVÉ (ne jamais publier)",
    "",
    "Généré par `infra/gen-connexions.py` depuis `secrets/secrets.json`. Dossier `secrets/` ignoré par Git.",
    "",
    "## Fiche demandée avant le POC",
    "",
    "| Élément | Valeur |",
    "|---|---|",
    "| OS des serveurs | Debian GNU/Linux 13.7 « trixie » (sans interface graphique) |",
    "| Serveur GLPI | SRV-GSI-01 – 10.10.10.20 – `srv-gsi-01.schaffter.lan` |",
    "| Serveur LDAP | SRV-LIN1-01 – 10.10.10.11 – `srv-lin1-01.schaffter.lan` |",
    f"| Compte Linux (SSH + sudo) | `{U}` / `{PW}` |",
    f"| SSH | `ssh {U}@10.10.10.20` (mot de passe accepté sur srv-gsi-01 pour ce compte uniquement ; clé `~/.ssh/poc-glpi_ed25519` partout) |",
    f"| Interface web GLPI | {g['url']} (HTTP redirigé vers HTTPS ; importer `infra/pki/ca.crt` dans le navigateur) |",
    f"| Admin GLPI (super-admin nominatif) | `{g['superadmin']}` / `{g['accounts'][g['superadmin']]}` |",
    f"| Compte de secours GLPI | `glpi` / `{g['accounts']['glpi']}` |",
    "",
    "## Comptes LDAP de démonstration (rôles du POC)",
    "",
    "| Rôle | Login | Mot de passe | Remarque |",
    "|---|---|---|---|",
]
out += [f"| {r} | `{u}` | `{l['users'][u]}` | {d} |" for r, u, d in POC_ROLES]
out += [
    "",
    "## Comptes GLPI par défaut (modifiés)",
    "",
    "| Compte | Nouveau mot de passe | État |",
    "|---|---|---|",
    f"| glpi | `{g['accounts']['glpi']}` | actif (secours) |",
    f"| tech | `{g['accounts']['tech']}` | actif |",
    f"| normal | `{g['accounts']['normal']}` | **désactivé** |",
    f"| post-only | `{g['accounts']['post-only']}` | **désactivé** |",
    "",
    "## Annuaire OpenLDAP",
    "",
    "| Élément | Valeur |",
    "|---|---|",
    "| URL | `ldap://srv-lin1-01.schaffter.lan:389` + StartTLS obligatoire |",
    "| Base DN | `dc=schaffter,dc=lan` |",
    f"| Admin annuaire | `{l['admin_dn']}` / `{l['admin_password']}` |",
    f"| Compte de service GLPI | `{l['glpi_bind_dn']}` / `{l['glpi_bind_password']}` |",
    "",
    "### Tous les utilisateurs LDAP",
    "",
    "| Login | Mot de passe |",
    "|---|---|",
]
out += [f"| `{u}` | `{p}` |" for u, p in l["users"].items()]
out += [
    "",
    "## Base de données GLPI",
    "",
    f"MariaDB local sur srv-gsi-01 : base `glpi`, utilisateur `glpi` / `{g['db_password']}` (root MariaDB : socket unix, via `sudo mariadb`).",
    "",
    "## Machines",
    "",
    "| Machine | IP | OS | Compte |",
    "|---|---|---|---|",
    f"| srv-lin1-01 | 10.10.10.11 | Debian 13.7 | `{U}` (sudo, clé SSH) |",
    f"| srv-gsi-01 | 10.10.10.20 | Debian 13.7 | `{U}` (sudo, clé ou mot de passe) |",
    f"| deb-client-01 | 10.10.10.31 | Debian 13.7 | `{U}` (sudo, clé SSH) |",
    f"| win-client-01 | 10.10.10.41 | Windows 11 Pro 23H2 | `{U}` (administrateur local) |",
    f"| snmp-printer-01 | 10.10.10.51 | Debian 13.7 (imprimante simulée) | `{U}` (sudo, clé SSH) |",
    "",
    f"Mot de passe `{U}` identique sur toutes les VM : `{PW}`. root verrouillé sur les Debian.",
    "",
]
if s.get("admin_password_old"):
    out += [f"⚠ win-client-01 : mot de passe pas encore changé, utiliser `{s['admin_password_old']}` en attendant.", ""]
out += [
    "## Choix propre au labo",
    "",
    f"Mot de passe commun `{PW}` pour tous les comptes saisis à la main (Linux, GLPI, LDAP) afin de simplifier",
    "la démonstration. En production : mots de passe uniques et aléatoires (comme les comptes de service ci-dessus).",
    "",
]
(ROOT / "secrets" / "CONNEXIONS-PRIVE.md").write_text("\n".join(out), encoding="utf-8")
print("CONNEXIONS-PRIVE.md régénéré")

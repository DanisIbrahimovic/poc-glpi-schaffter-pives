"""Génère les LDIF de données de l'annuaire (structure, compte de service, utilisateurs, groupes)
à partir de la liste ci-dessous, et les mots de passe aléatoires des comptes (secrets/secrets.json).

Usage : python -I ldap/gen-ldif.py     (depuis la racine du projet)
Les LDIF générés sont versionnés ; ils ne contiennent AUCUN mot de passe
(posés ensuite par rebuild-ldap.sh avec ldappasswd).
"""
import json
import secrets
import string
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "dc=schaffter,dc=lan"
MAILDOM = "schaffter.lan"

# uid, prénom, nom, fonction, département (ou), téléphone, groupes
USERS = [
    ("laurent.schaffter", "Laurent", "Schaffter", "PDG", "Direction", "+41 21 555 01 01", ["g-direction", "g-directeurs"]),
    ("sophie.meyer", "Sophie", "Meyer", "Assistante de direction", "Direction", "+41 21 555 01 02", ["g-direction"]),
    ("claire.dubois", "Claire", "Dubois", "Directrice Marketing", "Marketing", "+41 21 555 01 10", ["g-marketing", "g-directeurs"]),
    ("julien.favre", "Julien", "Favre", "Chargé de communication", "Marketing", "+41 21 555 01 11", ["g-marketing"]),
    ("marc.rochat", "Marc", "Rochat", "Directeur Exploitation", "Exploitation", "+41 21 555 01 20", ["g-exploitation", "g-directeurs"]),
    ("resp.info", "Danis", "Ibrahimovic", "Responsable informatique", "Informatique", "+41 21 555 01 21", ["g-informatique", "g-techniciens"]),
    ("kevin.morel", "Kevin", "Morel", "Technicien informatique (helpdesk)", "Informatique", "+41 21 555 01 22", ["g-informatique", "g-techniciens"]),
    # Informaticien NON helpdesker (rôle imposé par le POC) : pas dans g-techniciens
    ("nicolas.jeanneret", "Nicolas", "Jeanneret", "Administrateur systèmes", "Informatique", "+41 21 555 01 23", ["g-informatique"]),
    ("nathalie.girard", "Nathalie", "Girard", "Responsable Facilities", "Facilities", "+41 21 555 01 30", ["g-facilities", "g-directeurs"]),
    ("david.bonvin", "David", "Bonvin", "Collaborateur Facilities", "Facilities", "+41 21 555 01 31", ["g-facilities"]),
    ("isabelle.perret", "Isabelle", "Perret", "Directrice Service clientèle", "Service clientèle", "+41 21 555 01 40", ["g-service-clientele", "g-directeurs"]),
    ("thomas.jaquet", "Thomas", "Jaquet", "Responsable clientèle Yverdon", "Clientèle Yverdon", "+41 24 555 03 40", ["g-clientele-yverdon", "g-directeurs"]),
    ("laura.chevalley", "Laura", "Chevalley", "Vendeuse", "Clientèle Yverdon", "+41 24 555 03 41", ["g-clientele-yverdon"]),
    ("pierre.gerber", "Pierre", "Gerber", "Responsable clientèle Reconvilier", "Clientèle Reconvilier", "+41 32 555 02 40", ["g-clientele-reconvilier", "g-directeurs"]),
    ("emilie.voirol", "Emilie", "Voirol", "Technicienne SAV", "Clientèle Reconvilier", "+41 32 555 02 41", ["g-clientele-reconvilier"]),
    ("anne.berset", "Anne", "Berset", "Directrice Ressources Humaines", "Ressources Humaines", "+41 21 555 01 50", ["g-rh", "g-directeurs"]),
    ("celine.monnier", "Céline", "Monnier", "Gestionnaire RH", "Ressources Humaines", "+41 21 555 01 51", ["g-rh"]),
    ("philippe.buhler", "Philippe", "Bühler", "Directeur Finances & Compta", "Finances & Compta", "+41 21 555 01 60", ["g-finances", "g-directeurs"]),
    ("sandra.rossier", "Sandra", "Rossier", "Comptable", "Finances & Compta", "+41 21 555 01 61", ["g-finances"]),
    ("michel.tschanz", "Michel", "Tschanz", "Directeur Production", "Production", "+41 32 555 02 10", ["g-production", "g-directeurs"]),
    ("yves.schneider", "Yves", "Schneider", "Responsable de production Reconvilier", "Production", "+41 32 555 02 11", ["g-production", "g-directeurs"]),
    ("luca.ferrari", "Luca", "Ferrari", "Opérateur de production", "Production", "+41 32 555 02 12", ["g-production"]),
    ("patrick.vuilleumier", "Patrick", "Vuilleumier", "Directeur R&D", "Recherche & Développement", "+41 24 555 03 10", ["g-rd", "g-directeurs"]),
    ("aline.borel", "Aline", "Borel", "Ingénieure R&D", "Recherche & Développement", "+41 24 555 03 11", ["g-rd"]),
]

GROUPS = [
    ("g-direction", "Direction (PDG et comité de direction)"),
    ("g-marketing", "Département Marketing"),
    ("g-exploitation", "Département Exploitation (direction)"),
    ("g-informatique", "Service Informatique"),
    ("g-facilities", "Service Facilities"),
    ("g-service-clientele", "Département Service clientèle (direction)"),
    ("g-clientele-yverdon", "Service clientèle Yverdon"),
    ("g-clientele-reconvilier", "Service clientèle Reconvilier"),
    ("g-rh", "Ressources Humaines"),
    ("g-finances", "Finances & Compta"),
    ("g-production", "Production"),
    ("g-rd", "Recherche & Développement"),
    ("g-directeurs", "Transverse : tous les directeurs et responsables"),
    ("g-techniciens", "Transverse : techniciens du service informatique"),
]


def attr(name, value):
    """Ligne LDIF ; encodage base64 si non ASCII."""
    if all(32 <= ord(c) < 127 for c in value) and not value.startswith((" ", ":", "<")):
        return f"{name}: {value}"
    import base64
    return f"{name}:: {base64.b64encode(value.encode('utf-8')).decode()}"


def write(name, blocks):
    text = "# Généré par ldap/gen-ldif.py - ne pas modifier à la main\n\n" + "\n\n".join(blocks) + "\n"
    (ROOT / "ldap" / name).write_text(text, encoding="utf-8", newline="\n")


def main():
    write("10-structure.ldif", [
        "\n".join([f"dn: ou={ou},{BASE}", "objectClass: organizationalUnit", f"ou: {ou}", attr("description", d)])
        for ou, d in (("users", "Comptes des collaborateurs"), ("groups", "Groupes (départements et transverses)"),
                      ("services", "Comptes de service applicatifs"))
    ])
    write("20-services.ldif", ["\n".join([
        f"dn: cn=glpi-bind,ou=services,{BASE}",
        "objectClass: organizationalRole", "objectClass: simpleSecurityObject",
        "cn: glpi-bind",
        "description: Compte de service GLPI (lecture seule ou=users et ou=groups)",
        "userPassword: {SSHA}remplace-par-rebuild-ldap.sh",
    ])])
    blocks = []
    for uid, gn, sn, title, dept, tel, _ in USERS:
        blocks.append("\n".join([
            f"dn: uid={uid},ou=users,{BASE}",
            "objectClass: inetOrgPerson",
            f"uid: {uid}", attr("cn", f"{gn} {sn}"), attr("givenName", gn), attr("sn", sn),
            attr("displayName", f"{gn} {sn}"), f"mail: {uid}@{MAILDOM}", f"telephoneNumber: {tel}",
            attr("title", title), attr("departmentNumber", dept), "o: Schaffter Pives",
        ]))
    write("30-users.ldif", blocks)
    blocks = []
    for cn, desc in GROUPS:
        members = [u[0] for u in USERS if cn in u[6]]
        assert members, cn
        blocks.append("\n".join(
            [f"dn: cn={cn},ou=groups,{BASE}", "objectClass: groupOfNames", f"cn: {cn}", attr("description", desc)]
            + [f"member: uid={m},ou=users,{BASE}" for m in members]))
    write("40-groups.ldif", blocks)

    # Mots de passe (créés une seule fois, conservés ensuite)
    sp = ROOT / "secrets" / "secrets.json"
    s = json.loads(sp.read_text(encoding="utf-8-sig"))
    alphabet = string.ascii_letters + string.digits + "-_.+"
    gen = lambda n: "".join(secrets.choice(alphabet) for _ in range(n))
    ldap = s.setdefault("ldap", {})
    ldap.setdefault("admin_dn", f"cn=admin,{BASE}")
    ldap.setdefault("admin_password", gen(24))
    ldap.setdefault("glpi_bind_dn", f"cn=glpi-bind,ou=services,{BASE}")
    ldap.setdefault("glpi_bind_password", gen(24))
    users = ldap.setdefault("users", {})
    for u in USERS:
        users.setdefault(u[0], gen(14))
    sp.write_text(json.dumps(s, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"{len(USERS)} utilisateurs, {len(GROUPS)} groupes")


if __name__ == "__main__":
    main()

"""Prépare l'enregistrement SNMP rejoué par snmpsim sur snmp-printer-01.

Source : enregistrement d'une VRAIE imprimante Brother HL-5370DW (fichier de test du projet LibreNMS,
tests/snmpsim/brother_hl5370dw.snmprec, licence GPL-3.0). Seules les valeurs propres au labo sont modifiées :
nom, contact, emplacement et adresse IP. Le reste (modèle, MAC, n° de série, compteur de pages, consommables)
est celui de l'imprimante réelle.

Usage : python -I glpi/snmp/build-snmprec.py <source.snmprec> <sortie.snmprec>
Format snmprec : OID|type|valeur, lignes triées par OID.
"""
import sys

IP = "10.10.10.51"
OVERRIDES = {
    "1.3.6.1.2.1.1.4.0": ("4", "Service informatique Schaffter Pives"),          # sysContact
    "1.3.6.1.2.1.1.5.0": ("4", "PRN-RCV-PROD-01"),                               # sysName
    "1.3.6.1.2.1.1.6.0": ("4", "Reconvilier > Usine > Atelier de production B"),  # sysLocation = nom complet du lieu GLPI
}


def oid_key(oid):
    return tuple(int(x) for x in oid.split("."))


def main():
    src, dst = sys.argv[1:3]
    rows = {}
    for line in open(src, encoding="utf-8"):
        line = line.rstrip("\r\n")
        if not line:
            continue
        oid, typ, val = line.split("|", 2)
        # Table ipAddrTable : on remplace l'IP d'origine (10.0.0.146) par celle du labo
        if oid.startswith("1.3.6.1.2.1.4.20.1.") and oid.endswith(".10.0.0.146"):
            oid = oid[: -len("10.0.0.146")] + IP
        rows[oid] = (typ, val)
    rows.update(OVERRIDES)
    rows[f"1.3.6.1.2.1.4.20.1.1.{IP}"] = ("64", IP)  # ipAdEntAddr
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        for oid in sorted(rows, key=oid_key):
            typ, val = rows[oid]
            f.write(f"{oid}|{typ}|{val}\n")
    print(f"{len(rows)} OID écrits dans {dst}")


if __name__ == "__main__":
    main()

"""Crée une petite ISO contenant autounattend.xml + setup-win.ps1 pour win-client-01.

Usage : python build-unattend-iso.py <autounattend.xml> <setup-win.ps1> <iso_sortie>
Windows Setup cherche autounattend.xml à la racine de tous les lecteurs amovibles.
Dépendance : pip install pycdlib
"""
import io
import sys

import pycdlib


def main():
    xml, ps1, out = sys.argv[1:4]
    iso = pycdlib.PyCdlib()
    iso.new(joliet=3, vol_ident="UNATTEND")
    for src, iso_name, long_name in ((xml, "/AUTOUNAT.XML;1", "/autounattend.xml"),
                                     (ps1, "/SETUPWIN.PS1;1", "/setup-win.ps1")):
        data = open(src, "rb").read()
        iso.add_fp(io.BytesIO(data), len(data), iso_path=iso_name, joliet_path=long_name)
    iso.write(out)
    iso.close()
    print("ISO écrite :", out)


if __name__ == "__main__":
    main()

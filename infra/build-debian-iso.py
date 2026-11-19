"""Construit l'ISO Debian d'installation automatique du POC GLPI.

Usage : python build-debian-iso.py <iso_source> <iso_sortie> <secrets.json>

- ajoute preseed.cfg et postinstall.sh (générés depuis les gabarits de infra/debian/)
  à la racine de l'ISO ;
- remplace le menu de démarrage BIOS (isolinux) et UEFI (grub) par une entrée
  unique « installation automatique » lancée après 2 secondes.
Dépendance : pip install pycdlib
"""
import io
import json
import sys
from pathlib import Path

import pycdlib

HERE = Path(__file__).resolve().parent
BOOT_ARGS = ("auto=true priority=critical preseed/file=/cdrom/preseed.cfg "
             "locale=fr_CH.UTF-8 keymap=ch(fr) "
             "netcfg/get_hostname=debian netcfg/get_domain=schaffter.lan "
             "vga=788")

ISOLINUX_CFG = f"""# POC GLPI - installation automatique
path
prompt 0
timeout 20
default auto
label auto
  kernel /install.amd/vmlinuz
  append {BOOT_ARGS} initrd=/install.amd/initrd.gz --- quiet
"""

GRUB_CFG = f"""# POC GLPI - installation automatique
set timeout=2
set default=0
menuentry 'Installation automatique POC GLPI' {{
    linux  /install.amd/vmlinuz {BOOT_ARGS} --- quiet
    initrd /install.amd/initrd.gz
}}
"""


def render(tpl: Path, secrets: dict) -> bytes:
    text = tpl.read_text(encoding="utf-8")
    text = (text.replace("__ADMIN_USER__", secrets["admin_user"])
                .replace("__ADMIN_PWHASH__", secrets["admin_password_hash"])
                .replace("__SSH_PUBKEY__", secrets["ssh_public_key"]))
    for ph in ("__ADMIN_USER__", "__ADMIN_PWHASH__", "__SSH_PUBKEY__"):
        assert ph not in text, f"{ph} non remplacé dans {tpl.name}"
    return text.replace("\r\n", "\n").encode("utf-8")


def replace_file(iso, iso_path, rr_name, joliet_path, data: bytes):
    try:
        iso.rm_file(iso_path=iso_path, joliet_path=joliet_path)
    except pycdlib.pycdlibexception.PyCdlibInvalidInput:
        pass  # le fichier n'existe pas encore
    iso.add_fp(io.BytesIO(data), len(data), iso_path=iso_path,
               rr_name=rr_name, joliet_path=joliet_path)


def main():
    src, dst, secrets_file = sys.argv[1:4]
    secrets = json.loads(Path(secrets_file).read_text(encoding="utf-8-sig"))
    iso = pycdlib.PyCdlib()
    iso.open(src)
    replace_file(iso, "/PRESEED.CFG;1", "preseed.cfg", "/preseed.cfg",
                 render(HERE / "debian" / "preseed.cfg.tpl", secrets))
    replace_file(iso, "/POSTINST.SH;1", "postinstall.sh", "/postinstall.sh",
                 render(HERE / "debian" / "postinstall.sh.tpl", secrets))
    replace_file(iso, "/ISOLINUX/ISOLINUX.CFG;1", "isolinux.cfg",
                 "/isolinux/isolinux.cfg", ISOLINUX_CFG.encode())
    replace_file(iso, "/BOOT/GRUB/GRUB.CFG;1", "grub.cfg",
                 "/boot/grub/grub.cfg", GRUB_CFG.encode())
    iso.write(dst)
    iso.close()
    print("ISO écrite :", dst)


if __name__ == "__main__":
    main()

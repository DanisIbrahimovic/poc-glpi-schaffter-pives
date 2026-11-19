"""Construit rendu/Rapport-POC-GLPI-Schaffter-Pives.pdf à partir des chapitres Markdown de docs/ (même source que le wiki).
pandoc (Markdown -> HTML autonome, table des matières numérotée, images intégrées) puis Chromium/Playwright (HTML -> PDF A4).
L'annexe « Connexions » AVEC les mots de passe est générée depuis secrets/CONNEXIONS-PRIVE.md au moment de la
construction : elle n'existe que dans le PDF (rendu sur Moodle), jamais dans le dépôt ni sur le wiki.
Usage : python -I infra/doc/build-pdf.py
"""
import datetime
import os
import re
import subprocess
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
OUT = ROOT / "rendu" / "Rapport-POC-GLPI-Schaffter-Pives.pdf"
PANDOC = Path(os.environ["LOCALAPPDATA"]) / "Pandoc" / "pandoc.exe"
CHAPTERS = sorted(p for p in DOCS.glob("[0-9][0-9]-*.md"))

CSS = """
@page { size: A4; margin: 18mm 16mm 20mm 16mm; }
body { font-family: "Segoe UI", Arial, sans-serif; font-size: 10.5pt; line-height: 1.45; color: #1d2433; max-width: none; margin: 0; }
h1 { page-break-before: always; color: #1f3a68; border-bottom: 2px solid #1f3a68; padding-bottom: 4px; font-size: 20pt; }
h2 { color: #1f3a68; font-size: 14pt; margin-top: 1.4em; } h3 { font-size: 12pt; }
table { border-collapse: collapse; width: 100%; font-size: 8.8pt; margin: .6em 0; page-break-inside: auto; }
th, td { border: 1px solid #b8c2d3; padding: 3px 5px; vertical-align: top; word-break: break-word; }
th { background: #e8eef7; } tr { page-break-inside: avoid; }
img { max-width: 100%; max-height: 165mm; display: block; margin: .5em auto; border: 1px solid #ccd; page-break-inside: avoid; }
code { font-family: Consolas, monospace; font-size: 8.8pt; background: #f2f4f8; }
pre { background: #f2f4f8; padding: 6px 8px; font-size: 8.2pt; white-space: pre-wrap; word-break: break-all; page-break-inside: avoid; }
blockquote { border-left: 4px solid #e0a100; background: #fff8e6; margin: .6em 0; padding: 4px 10px; }
nav#TOC { page-break-after: always; } nav#TOC ul { list-style: none; padding-left: 1.2em; } nav#TOC > ul { padding-left: 0; }
nav#TOC a { color: #1d2433; text-decoration: none; } nav#TOC::before { content: "Table des matières"; font-size: 20pt; color: #1f3a68; font-weight: bold; }
.titlepage { height: 250mm; display: flex; flex-direction: column; justify-content: center; text-align: center; page-break-after: always; }
.titlepage h1.t { border: none; page-break-before: avoid; font-size: 30pt; margin: 0; }
.titlepage p { font-size: 13pt; margin: .35em; }
figure { margin: 0; } figcaption { text-align: center; font-size: 8.5pt; color: #555; }
"""


def admonitions_to_quotes(md):
    """!!! type "Titre"\\n    texte -> > **Titre** — texte (pandoc ne connaît pas la syntaxe MkDocs)."""
    out, lines, i = [], md.splitlines(), 0
    while i < len(lines):
        m = re.match(r'^!!!\s+\w+\s+"(.*)"\s*$', lines[i])
        if m:
            body = []
            i += 1
            while i < len(lines) and (lines[i].startswith("    ") or not lines[i].strip()):
                if lines[i].strip():
                    body.append(lines[i].strip())
                i += 1
            out.append(f"> **{m.group(1)}** — " + " ".join(body))
            out.append("")
            continue
        out.append(lines[i])
        i += 1
    return "\n".join(out)


def main():
    today = datetime.date.today().strftime("%d.%m.%Y")
    parts = []
    for ch in CHAPTERS:
        txt = ch.read_text(encoding="utf-8")
        txt = re.sub(r"\]\(([0-9][0-9]-[a-z-]+)\.md\)", r"](#\1)", txt)  # liens entre chapitres
        parts.append(admonitions_to_quotes(txt))
    # Page de garde du wiki (tableau des connexions sans mot de passe) en tête de l'annexe
    priv = (ROOT / "secrets" / "CONNEXIONS-PRIVE.md").read_text(encoding="utf-8")
    priv = re.sub(r"^# .*\n", "", priv, count=1)
    priv = re.sub(r"^(#{2,3}) (.*)$", r"\1 \2 {.unnumbered}", priv, flags=re.M)  # sous-titres non numérotés
    parts.append("# Annexe – Connexions du labo (avec mots de passe) {.unnumbered}\n\n"
                 "> **Confidentiel** — cette annexe figure uniquement dans le PDF rendu sur Moodle ; "
                 "le wiki public ne contient aucun mot de passe.\n\n" + priv)
    md = "\n\n".join(parts)

    title = f"""<div class="titlepage">
<p style="font-size:12pt;color:#555">CPNV – ES Ingénierie des systèmes – Module GSI</p>
<h1 class="t">POC GLPI</h1><p style="font-size:20pt;color:#1f3a68"><b>Schaffter Pives</b></p>
<p>Gestion de parc, inventaire et helpdesk avec GLPI 12.0.2</p><br>
<p>Danis Ibrahimovic et <i>binôme (à compléter)</i></p>
<p>{today}</p>
<p style="margin-top:3em;font-size:10pt;color:#555">Wiki : https://danisibrahimovic.github.io/poc-glpi-schaffter-pives/</p>
</div>"""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "rapport.md").write_text(md, encoding="utf-8")
        (tmp / "style.css").write_text(CSS, encoding="utf-8")
        (tmp / "title.html").write_text(title, encoding="utf-8")
        html = tmp / "rapport.html"
        subprocess.run([str(PANDOC), str(tmp / "rapport.md"), "-f", "markdown",
                        "-t", "html5", "-s", "--toc", "--toc-depth=2", "--number-sections",
                        "--embed-resources", "--resource-path", str(DOCS),
                        "--metadata", "pagetitle=Rapport POC GLPI - Schaffter Pives", "--metadata", "lang=fr",
                        "-c", str(tmp / "style.css"), "--include-before-body", str(tmp / "title.html"),
                        "-o", str(html)], check=True)
        OUT.parent.mkdir(exist_ok=True)
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page()
            page.goto(html.as_uri(), wait_until="load")
            page.pdf(path=str(OUT), format="A4", print_background=True, display_header_footer=True,
                     header_template="<span></span>",
                     footer_template='<div style="font-size:8px;width:100%;text-align:center;color:#666">'
                                     'POC GLPI – Schaffter Pives — page <span class="pageNumber"></span> / '
                                     '<span class="totalPages"></span></div>',
                     margin={"top": "16mm", "bottom": "18mm", "left": "14mm", "right": "14mm"})
            b.close()
    print("PDF :", OUT, f"{OUT.stat().st_size / 1e6:.1f} Mo")


if __name__ == "__main__":
    main()

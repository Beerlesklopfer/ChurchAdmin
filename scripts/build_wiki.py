#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Jörg Bernau <Joerg@Bernau.family>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Erzeugt das GitHub-Wiki aus README.md, demo/README.md und docs/*.md.

Dieselben Dateien sind auch die Quelle der Projektseite (site/). Das Wiki wird nie von Hand
bearbeitet, sondern bei jedem Push auf main neu erzeugt (.github/workflows/wiki.yml).

Das Wiki-Repository ist als Git-Submodule unter wiki/ eingebunden (Ausgabe, nicht Quelle):

    git submodule update --init --remote wiki     # Wiki holen
    scripts/build_wiki.py                         # Seiten nach wiki/ erzeugen
    cd wiki && git commit -am "..." && git push   # Wiki veroeffentlichen
    cd .. && git add wiki                         # Stand im Haupt-Repo festhalten

Der Workflow macht das bei jedem Push auf main automatisch (ohne den Stand im Haupt-Repo
nachzuziehen; dafuer genuegt "git submodule update --remote wiki").

Aufruf: scripts/build_wiki.py [zielverzeichnis]   (Standard: wiki/)

Umsetzung:
- README.md -> Home.md, demo/README.md -> Demo.md, docs/<x>.md -> <Titel>.md (Titel aus PAGES)
- Links auf diese Dateien werden zu Wiki-Links, andere Repo-Pfade zu GitHub-Links
- Bilder (docs/screenshots/...) zeigen auf raw.githubusercontent.com
- _Sidebar.md und _Footer.md mit Navigation und Hinweis auf die Quelle
"""
import posixpath
import re
import sys
from pathlib import Path

REPO = "https://github.com/Beerlesklopfer/ChurchAdmin"
RAW = "https://raw.githubusercontent.com/Beerlesklopfer/ChurchAdmin/main"
SITE = "https://churchadmin.bernau.family"
ROOT = Path(__file__).resolve().parent.parent

# Quelle im Repository -> Wiki-Seitenname (Reihenfolge = Sidebar)
PAGES = {
    "README.md": "Home",
    "demo/README.md": "Demo",
    "docs/architecture.md": "Architektur",
    "docs/configuration.md": "Konfiguration",
    "docs/ldap-schemas.md": "LDAP-Schemas",
    "docs/ldap-security.md": "LDAP-Sicherheit",
    "docs/postfix.md": "Postfix",
    "docs/nextcloud.md": "Nextcloud",
}

LINK = re.compile(r"(!?)\[([^\]]*)\]\(([^)\s]+)(\s+\"[^\"]*\")?\)")


def rewrite(target, source):
    """Relativen Link/Bildpfad aus `source` fuer das Wiki umschreiben."""
    if re.match(r"^[a-z]+:", target) or target.startswith("#"):
        return target
    path, _, frag = target.partition("#")
    repo_path = posixpath.normpath(posixpath.join(posixpath.dirname(source), path))
    anchor = f"#{frag}" if frag else ""
    if repo_path in PAGES:
        return PAGES[repo_path] + anchor
    if path == "":
        return None
    return repo_path + ("/" if path.endswith("/") else "") + anchor


def convert(text, source):
    def repl(m):
        bang, label, target, title = m.group(1), m.group(2), m.group(3), m.group(4) or ""
        new = rewrite(target, source)
        if new is None:
            return m.group(0)
        if not re.match(r"^[a-z]+:", new) and not new.startswith("#") and new.split("#")[0] not in PAGES.values():
            mode = "tree" if new.split("#")[0].endswith("/") else "blob"
            new = f"{RAW}/{new}" if bang else f"{REPO}/{mode}/main/{new}"
        return f"{bang}[{label}]({new}{title})"

    out, in_code = [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_code = not in_code
        out.append(line if in_code else LINK.sub(repl, line))
    return "\n".join(out) + "\n"


def main():
    if len(sys.argv) > 2:
        sys.exit(__doc__)
    dest = Path(sys.argv[1]) if len(sys.argv) == 2 else ROOT / "wiki"
    dest.mkdir(parents=True, exist_ok=True)

    for source, name in PAGES.items():
        text = (ROOT / source).read_text(encoding="utf-8")
        (dest / f"{name}.md").write_text(convert(text, source), encoding="utf-8")

    sidebar = ["**ChurchAdmin**", ""]
    sidebar += [f"- [{'Start' if n == 'Home' else n}]({n})" for n in PAGES.values()]
    sidebar += ["", f"[Projektseite]({SITE}) · [Quellcode]({REPO})"]
    (dest / "_Sidebar.md").write_text("\n".join(sidebar) + "\n", encoding="utf-8")

    (dest / "_Footer.md").write_text(
        "Dieses Wiki wird automatisch aus `README.md`, `demo/README.md` und `docs/` erzeugt. "
        f"Änderungen bitte als Pull Request im [Repository]({REPO}), nicht hier im Wiki.\n",
        encoding="utf-8")

    # Seiten, die es nicht mehr gibt, entfernen
    keep = {f"{n}.md" for n in PAGES.values()} | {"_Sidebar.md", "_Footer.md"}
    for f in dest.glob("*.md"):
        if f.name not in keep:
            f.unlink()
    print(f"Wiki erzeugt: {len(PAGES)} Seiten in {dest}")


if __name__ == "__main__":
    main()

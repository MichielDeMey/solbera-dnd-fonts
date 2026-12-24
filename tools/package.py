#!/usr/bin/env python3
"""Build the npm package into _package/: all fonts as OTF and WOFF2, with a stylesheet.

    pip install -r tools/requirements-site.txt
    python tools/package.py
    npm publish ./_package
"""

import json
import shutil
from pathlib import Path

from dndfonts.web import FAMILIES, webfonts

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "_package"
# npm never accepts the same version twice, so this can run ahead of the version in the fonts
VERSION = "4.3.1"

MANIFEST = {
    "name": "dnd-gent-fonts",
    "version": VERSION,
    "description": "Solbera's D&D 5e fonts for every Latin-script language, as OTF and WOFF2",
    "keywords": ["dnd", "d&d", "5e", "fonts", "font", "webfont", "woff2", "otf", "solbera"],
    "homepage": "https://dnd-gent.github.io/solbera-dnd-fonts/",
    "bugs": "https://github.com/dnd-gent/solbera-dnd-fonts/issues",
    "repository": {"type": "git", "url": "git+https://github.com/dnd-gent/solbera-dnd-fonts.git"},
    "license": "CC-BY-SA-4.0",
    "style": "fonts.css",
    "files": ["fonts.css", "fonts", *FAMILIES],
}


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    for name in ("README.md", "LICENSE"):
        shutil.copy(ROOT / name, OUT)
    for folder in FAMILIES:
        shutil.copytree(ROOT / folder, OUT / folder, ignore=lambda _, names: [n for n in names if not n.endswith(".otf")])
    count = webfonts(ROOT, OUT)
    (OUT / "package.json").write_text(json.dumps(MANIFEST, indent=2) + "\n", "utf-8")
    print(f"{MANIFEST['name']} {VERSION}: {count} fonts")


if __name__ == "__main__":
    main()

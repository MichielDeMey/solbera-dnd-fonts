#!/usr/bin/env python3
"""Build the showcase website from site/ and the finished fonts into _site/.

    pip install -r tools/requirements-site.txt
    python tools/site.py
    python -m http.server -d _site
"""

import shutil
import zipfile
from pathlib import Path

from dndfonts.web import FAMILIES, webfonts

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "_site"
ZIP = "dnd-fonts-extended-latin.zip"
WEB_ZIP = "dnd-fonts-extended-latin-woff2.zip"


def archive(target):
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as pack:
        pack.write(ROOT / "LICENSE", "LICENSE.txt")
        for folder in FAMILIES:
            for path in sorted((ROOT / folder).glob("*.otf")):
                pack.write(path, f"{folder}/{path.name}")


def web_archive(target):
    """The web fonts with their stylesheet, for use on other websites."""
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as pack:
        pack.write(ROOT / "LICENSE", "LICENSE.txt")
        pack.write(OUT / "fonts.css", "fonts.css")
        for path in sorted((OUT / "fonts").glob("*.woff2")):
            pack.write(path, f"fonts/{path.name}", zipfile.ZIP_STORED)


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "site", OUT)

    count = webfonts(ROOT, OUT)
    archive(OUT / ZIP)
    web_archive(OUT / WEB_ZIP)
    sizes = ", ".join(f"{name} {(OUT / name).stat().st_size / 1e6:.1f} MB" for name in (ZIP, WEB_ZIP))
    print(f"{count} fonts, {sizes}")


if __name__ == "__main__":
    main()

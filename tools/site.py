#!/usr/bin/env python3
"""Build the showcase website from site/ and the finished fonts into _site/.

    pip install -r tools/requirements-site.txt
    python tools/site.py
    python -m http.server -d _site
"""

import shutil
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "_site"
ZIP = "dnd-fonts-extended-latin.zip"

# folder: name in CSS
FAMILIES = {
    "Nodesto Caps Condensed": "Nodesto Caps Condensed",
    "Mr Eaves": "Mr Eaves Small Caps",
    "Bookinsanity": "Bookinsanity",
    "Scaly Sans": "Scaly Sans",
    "Scaly Sans Caps": "Scaly Sans Caps",
    "Zatanna Misdirection": "Zatanna Misdirection",
    "Dungeon Drop Case": "Dungeon Drop Case",
    "Solbera Imitation": "Solbera Imitation",
}

FACE = """@font-face {{
  font-family: "{family}";
  src: url("{url}") format("woff2");
  font-weight: {weight};
  font-style: {style};
  font-display: swap;
}}
"""


def webfont(source, target):
    """Write a WOFF2 copy of the font."""
    font = TTFont(source)
    font.flavor = "woff2"
    target.parent.mkdir(parents=True, exist_ok=True)
    font.save(target)


def archive(target):
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as pack:
        pack.write(ROOT / "LICENSE", "LICENSE.txt")
        for folder in FAMILIES:
            for path in sorted((ROOT / folder).glob("*.otf")):
                pack.write(path, f"{folder}/{path.name}")


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "site", OUT)

    faces, jobs = [], []
    with ProcessPoolExecutor() as pool:
        for folder, name in FAMILIES.items():
            for path in sorted((ROOT / folder).glob("*.otf")):
                family = "Nodesto Caps Wide" if path.stem == "Nodesto Caps Wide" else name
                bold, italic = "Bold" in path.stem, "Italic" in path.stem
                label = "-".join(["bold"] * bold + ["italic"] * italic) or "regular"
                url = f"fonts/{family.lower().replace(' ', '-')}-{label}.woff2"
                jobs.append(pool.submit(webfont, path, OUT / url))
                faces.append(FACE.format(family=family, url=url, weight=700 if bold else 400, style="italic" if italic else "normal"))
        for job in jobs:
            job.result()

    (OUT / "fonts.css").write_text("\n".join(faces), "utf-8")
    archive(OUT / ZIP)
    print(f"{len(faces)} fonts, zip {(OUT / ZIP).stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()

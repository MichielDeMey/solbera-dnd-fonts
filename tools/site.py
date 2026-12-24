#!/usr/bin/env python3
"""Build the showcase website from site/ and the finished fonts into _site/.

    pip install -r tools/requirements-site.txt
    python tools/site.py
    python -m http.server -d _site
"""

import shutil
import unicodedata
import zipfile
from html import escape
from pathlib import Path

from fontTools.ttLib import TTFont

from dndfonts.web import FAMILIES, webfonts

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "_site"
ZIP = "dnd-fonts-extended-latin.zip"
WEB_ZIP = "dnd-fonts-extended-latin-woff2.zip"

# The columns of the table of characters: class in the stylesheet, name above the column
COLUMNS = {
    "nodesto": "Nodesto",
    "nodesto wide": "Nodesto Wide",
    "solbera": "Solbera",
    "bookinsanity": "Bookinsanity",
    "mr-eaves": "Mr Eaves",
    "scaly-sans": "Scaly Sans",
    "zatanna": "Zatanna",
    "scaly-caps": "Scaly Caps",
    "dungeon": "Dungeon",
}
LATIN_1 = {
    "Signs": [*range(0x20, 0x30), *range(0x3A, 0x41), *range(0x5B, 0x61), *range(0x7B, 0x7F)],
    "Figures": range(0x30, 0x3A),
    "Capitals": range(0x41, 0x5B),
    "Lowercase": range(0x61, 0x7B),
    "More signs": [*range(0xA0, 0xC0), 0xD7, 0xF7],
    "Accented capitals": [c for c in range(0xC0, 0xDF) if c != 0xD7],
    "Accented lowercase": [c for c in range(0xDF, 0x100) if c != 0xF7],
}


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


def check_latin_1():
    """Stop if a font lacks one of the characters that the table shows."""
    wanted = {code for codes in LATIN_1.values() for code in codes}
    assert len(wanted) == 191
    for folder in FAMILIES:
        for path in (ROOT / folder).glob("*.otf"):
            if missing := wanted - TTFont(path).getBestCmap().keys():
                raise SystemExit(f"{path.name} lacks " + ", ".join(f"U+{code:04X}" for code in sorted(missing)))


def character_name(code):
    """Unicode's name, shorter: Capital E with acute."""
    name = unicodedata.name(chr(code)).lower()
    for case in ("capital", "small"):
        if name.startswith(start := f"latin {case} letter "):
            letter, *rest = name.removeprefix(start).split(" ")
            letter = letter.upper() if case == "capital" and len(letter) < 3 else letter
            name = " ".join([case, letter, *rest])
    return name[0].upper() + name[1:]


def character_table():
    def cells(content):
        return "".join(f'<td class="{column}">{content}</td>' for column in COLUMNS)

    heads = "".join(f'<th scope="col" class="{column}">{name}</th>' for column, name in COLUMNS.items())
    rows = [f'<table data-style="regular">\n<thead><tr><th scope="col">Character</th>{heads}</tr></thead>']
    for group, codes in LATIN_1.items():
        rows.append(f'<tbody>\n<tr class="group"><th scope="rowgroup">{group}</th>{cells("")}</tr>')
        for code in codes:
            shown = escape(chr(code))
            if code in (0x20, 0xA0):
                shown = f"<i>&#{code};</i>"
            elif code == 0xAD:
                shown = "<small>only at a line end</small>"
            rows.append(f'<tr><th scope="row"><b>U+{code:04X}</b><span>{character_name(code)}</span></th>{cells(shown)}</tr>')
        rows.append("</tbody>")
    return "\n".join([*rows, "</table>"])


def main():
    check_latin_1()
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "site", OUT)

    page = OUT / "characters.html"
    page.write_text(page.read_text("utf-8").replace("<!-- table -->", character_table()), "utf-8")

    count = webfonts(ROOT, OUT)
    archive(OUT / ZIP)
    web_archive(OUT / WEB_ZIP)
    sizes = ", ".join(f"{name} {(OUT / name).stat().st_size / 1e6:.1f} MB" for name in (ZIP, WEB_ZIP))
    print(f"{count} fonts, {sizes}")


if __name__ == "__main__":
    main()

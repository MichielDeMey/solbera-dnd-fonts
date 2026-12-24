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

from dndfonts.web import FAMILIES, style, webfonts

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
STYLES = ("regular", "bold", "italic", "bold-italic")
# The rows, by section
GROUPS = {
    "Signs": [*range(0x20, 0x30), *range(0x3A, 0x41), *range(0x5B, 0x61), *range(0x7B, 0x7F)],
    "Figures": range(0x30, 0x3A),
    "Capitals": range(0x41, 0x5B),
    "Lowercase": range(0x61, 0x7B),
    "Latin-1 signs": [*range(0xA0, 0xC0), 0xD7, 0xF7],
    "Latin-1 capitals": range(0xC0, 0xDF),
    "Latin-1 lowercase": range(0xDF, 0x100),
    "Latin Extended-A": range(0x100, 0x180),
    "Latin Extended-B": range(0x180, 0x250),
    "Latin Extended Additional": range(0x1E00, 0x1EA0),
    "Vietnamese": range(0x1EA0, 0x1F00),
    "Latin Extended-C, D and E": [*range(0x2C60, 0x2C80), *range(0xA720, 0xA800), *range(0xAB30, 0xAB70)],
    "Phonetic and Greek letters": [*range(0x250, 0x2B0), *range(0x370, 0x400), *range(0x1D00, 0x1DC0)],
    "Modifier letters": range(0x2B0, 0x300),
    "Combining marks": [*range(0x300, 0x370), *range(0x1DC0, 0x1E00)],
    "Punctuation and spaces": [*range(0x2000, 0x2070), *range(0x2E00, 0x2E80)],
    "Numbers, currency and symbols": range(0x2070, 0x2C00),
}
# Unicode 16 names, which Python 3.13 does not know yet
NEW_NAMES = {
    0xA7CB: "LATIN CAPITAL LETTER RAMS HORN",
    0xA7CC: "LATIN CAPITAL LETTER S WITH DIAGONAL STROKE",
    0xA7CD: "LATIN SMALL LETTER S WITH DIAGONAL STROKE",
    0xA7DA: "LATIN CAPITAL LETTER LAMBDA",
    0xA7DB: "LATIN SMALL LETTER LAMBDA",
    0xA7DC: "LATIN CAPITAL LETTER LAMBDA WITH STROKE",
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


def characters_by_font():
    """The characters of every font, as {(column, style): codes}, without control characters."""
    folders = dict(zip(FAMILIES, ("nodesto", "mr-eaves", "bookinsanity", "scaly-sans", "scaly-caps", "zatanna", "dungeon", "solbera")))
    fonts = {}
    for folder, column in folders.items():
        for path in (ROOT / folder).glob("*.otf"):
            key = ("nodesto wide" if path.stem == "Nodesto Caps Wide" else column), style(path)
            fonts[key] = {code for code in TTFont(path).getBestCmap() if code >= 0x20}
    return fonts


def character_name(code):
    """Unicode's name, shorter: Capital E with acute."""
    name = (NEW_NAMES.get(code) or unicodedata.name(chr(code))).lower()
    for case in ("capital", "small"):
        if name.startswith(start := f"latin {case} letter "):
            letter, *rest = name.removeprefix(start).split(" ")
            letter = letter.upper() if case == "capital" and len(letter) < 3 else letter
            name = " ".join([case, letter, *rest])
    return name[0].upper() + name[1:]


def shown(code):
    """How a character appears in the table: some need help to be seen."""
    char = chr(code)
    if code == 0xAD:
        return "<small>only at a line end</small>"
    if code == 0x34F or unicodedata.category(char) == "Cf":
        return "<small>invisible</small>"
    if unicodedata.category(char) == "Zs":
        return f"<i>&#{code};</i>"
    if unicodedata.combining(char):
        return f"◌{char}◌" if 0x35C <= code <= 0x362 else f"◌{char}"
    return escape(char)


def character_table():
    """The links to the sections, the table, and how many characters it has."""
    fonts = characters_by_font()
    left = set.union(*fonts.values())
    total = len(left)

    def cell(column, code):
        gaps = " ".join(s for s in STYLES if (column, s) in fonts and code not in fonts[column, s])
        return f'<td class="{column}"' + (f' data-not="{gaps}"' if gaps else "") + f">{shown(code)}</td>"

    links = []
    heads = "".join(f'<th scope="col" class="{column}">{name}</th>' for column, name in COLUMNS.items())
    blanks = "".join(f'<td class="{column}"></td>' for column in COLUMNS)
    rows = [f'<table data-style="regular">\n<thead><tr><th scope="col">Character</th>{heads}</tr></thead>']
    for group, codes in GROUPS.items():
        anchor = group.lower().replace(",", "").replace(" ", "-")
        codes = [code for code in codes if code in left]
        left -= set(codes)
        links.append(f'<li><a href="#{anchor}">{group}</a></li>')
        rows.append(f'<tbody id="{anchor}">\n<tr class="group"><th scope="rowgroup">{group}</th>{blanks}</tr>')
        for code in codes:
            cells = "".join(cell(column, code) for column in COLUMNS)
            rows.append(f'<tr><th scope="row"><b>U+{code:04X}</b><span>{character_name(code)}</span></th>{cells}</tr>')
        rows.append("</tbody>")
    if left:
        raise SystemExit("No section in GROUPS for " + ", ".join(f"U+{code:04X}" for code in sorted(left)))
    return "\n".join(links), "\n".join([*rows, "</table>"]), f"{total:,}"


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "site", OUT)

    page = OUT / "characters.html"
    text = page.read_text("utf-8")
    for mark, content in zip(("<!-- links -->", "<!-- table -->", "<!-- count -->"), character_table()):
        text = text.replace(mark, content)
    page.write_text(text, "utf-8")

    count = webfonts(ROOT, OUT)
    archive(OUT / ZIP)
    web_archive(OUT / WEB_ZIP)
    sizes = ", ".join(f"{name} {(OUT / name).stat().st_size / 1e6:.1f} MB" for name in (ZIP, WEB_ZIP))
    print(f"{count} fonts, {sizes}")


if __name__ == "__main__":
    main()

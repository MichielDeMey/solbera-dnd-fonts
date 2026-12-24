"""WOFF2 copies of the finished fonts, with a stylesheet."""

from concurrent.futures import ProcessPoolExecutor

from fontTools.ttLib import TTFont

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


def style(path):
    """regular, bold, italic, bold-italic, semibold or semibold-italic."""
    return "-".join(word.lower() for word in ("Semibold", "Bold", "Italic") if word in path.stem) or "regular"


def webfont(source, target):
    """Write a WOFF2 copy of the font."""
    font = TTFont(source, recalcTimestamp=False)
    font.flavor = "woff2"
    target.parent.mkdir(parents=True, exist_ok=True)
    font.save(target)


def webfonts(root, out):
    """Write fonts/*.woff2 and fonts.css for all fonts into out, and return how many."""
    faces, jobs = [], []
    with ProcessPoolExecutor() as pool:
        for folder, name in FAMILIES.items():
            for path in sorted((root / folder).glob("*.otf")):
                family = "Nodesto Caps Wide" if path.stem == "Nodesto Caps Wide" else name
                label = style(path)
                url = f"fonts/{family.lower().replace(' ', '-')}-{label}.woff2"
                jobs.append(pool.submit(webfont, path, out / url))
                faces.append(FACE.format(family=family, url=url, weight=600 if "semibold" in label else 700 if "bold" in label else 400, style="italic" if "italic" in label else "normal"))
        for job in jobs:
            job.result()
    (out / "fonts.css").write_text("\n".join(faces), "utf-8")
    return len(faces)

"""Per-font settings. Everything not listed here is measured from the outlines."""

from dataclasses import dataclass, field
from math import radians, tan
from unicodedata import decomposition

from . import redrawn
from .bold import Weight


@dataclass(frozen=True)
class FontConfig:
    path: str
    # "mixed": real lowercase; "smallcaps": lowercase slots hold small capitals;
    # "dropcaps": lowercase slots repeat the capitals.
    kind: str
    # tangent of the italic slant; glyphs are straightened, built, slanted back
    slant: float = 0.0
    # terminals and serifs for drawn letters: "serif", "wedge", "sans", "ink", "ornate"
    style: str = "sans"
    # stem/hairline overrides per case, for outlines too ornate to measure
    weights: dict = field(default_factory=dict)
    # upstream characters whose glyphs are wrong and have to be rebuilt
    rebuild: str = ""
    # upstream characters mapped onto the glyph of another character
    remap: dict = field(default_factory=dict)
    # TrueType only: pixel sizes ttfautohint tunes for. One size keeps the file small
    # and is as sharp, but the ornate capitals need the whole range to be hinted at all.
    hint_sizes: tuple = (12, 12)
    # a weight nobody drew: draw it from `source` first (OpenType outlines only)
    source: str = ""
    bold: Weight | None = None
    # or the heavier font of the family: draw the Semibold halfway between `source` and that one
    blend: str = ""
    # letters that are rebuilt, but whose accents are the ones to rebuild with
    donors: str = ""
    # white to add between a letter and the accents above it, in ems: for a Bold whose
    # letters were made heavier without moving the accents out of the way
    raised: float = 0
    # Homebrewery's version, whose letter sizes and spacing are better than the original's
    fit: str = ""
    # accents that stand too far to the right: how far to move each to the left, as a part of the capital height
    accent_left: dict = field(default_factory=dict)
    # pairs the original kerns wrongly, and their right kerning: {first: {seconds: units}}
    kerning: dict = field(default_factory=dict)
    # a font whose upright full-height figures replace the old-style ones
    figures: str = ""
    # an upright font of the same design, and the signs to take from it
    sister: str = ""
    signs: str = ""
    # a font whose cedilla is taken, for one that has none
    cedilla: str = ""
    # a font whose raised letters are used, for one whose own letters are too rich at that size
    superiors: str = ""
    # an extra width: the finished `source` font stretched by this much, and its family name
    stretch: float = 1
    family: str = ""
    # an italic nobody drew: the finished upright `source` font slanted by this many degrees
    oblique: float = 0

    @property
    def kerned(self):
        """`kerning` by pair: {(first, second): units}."""
        return {(first, second): value for first, pairs in self.kerning.items() for seconds, value in pairs.items() for second in seconds}

    @property
    def lean(self):
        """`oblique` as a tangent."""
        return tan(radians(self.oblique))

    @property
    def upstream(self):
        """The file in sources/ this font is made from."""
        return self.source or self.path


ACCENTED_CAPS = "ÀÁÂÃÄÅÇÈÉÊËÌÍÎÏÑÒÓÔÕÖØÙÚÛÜÝ"
MR_EAVES = {"kind": "smallcaps", "style": "serif", "rebuild": "ÁÂÄÅÇÈÉÊËÍÎÏÑÒÓÔÖØÜß|", "remap": {"Þ": "þ", "þ": "Þ"}}
# Stems (80 units in the capitals, 71 in the small ones) gain half their weight,
# hairlines (37) a third. Bookinsanity, whose Bold was drawn, does much the same.
MR_EAVES_BOLD = Weight(
    ((15, 7), (37, 13), (55, 22), (71, 36), (80, 43), (100, 46), (125, 34), (170, 30)), redrawn=redrawn.MR_EAVES_BOLD
)
FIGURES, FIGURES_BOLD = "Scaly Sans Caps/Scaly Sans Caps.otf", "Homebrewery/Scaly Sans Bold.woff2"
ACCENTED = "".join(c for c in map(chr, range(0xC0, 0x180)) if decomposition(c))
# The infinity sign of Scaly Sans Caps is a multiplication sign, its division slash is
# half as high as it should be, the strokes of its double acute touch, and in the Bold ones the accents touch the letters
CAPS_SIGNS = "∞∕˝"
# Scaly Sans, drawn to the same measures, has these signs and its Caps version lacks them
SISTER, SISTER_BOLD = ({"sister": f"Scaly Sans/Scaly Sans{bold}.otf", "signs": "@#'\"^¤¥×©®™«»°•"} for bold in ("", " Bold"))
# except in the Bold, the euro is as low as a small letter, beside full-height figures
SCALY = "¨€"
# their acutes are off by twice as much as their graves; the Bold ones are the measure
CAPS_ACUTE = {"accent_left": {"É": 0.045, "é": 0.03}}
CAPS_BOLD = {"rebuild": CAPS_SIGNS + ACCENTED, "donors": "".join(c for c in ACCENTED if c not in "Åå"), "raised": 0.038}
# FA and Wa Wd Wq were pushed apart by what they should be pulled together (FÁ was right),
# and the kerning of P, was given to P;
BOOK_BOLD = {
    "style": "serif",
    "accent_left": {"Ú": 0.06, "Ý": 0.065, "ý": 0.05},
    "kerning": {"F": {"A": -105}, "W": {"aàáâãäåæ": -83, "dq": -73}, "P": {",": -200, ";": 0}},
}
# The original has this value, but a zero before it hides it. The other quotes do have it.
ITALIC_KERNING = {"‘": {"AÀÁÂÃÄÅ": -100}}

FONTS = (
    FontConfig("Bookinsanity/Bookinsanity.otf", "mixed", style="serif"),
    FontConfig("Bookinsanity/Bookinsanity Italic.otf", "mixed", slant=0.248, style="serif"),
    FontConfig("Bookinsanity/Bookinsanity Bold.otf", "mixed", **BOOK_BOLD),
    # Its italic is exactly halfway between the Italic and a Bold Italic, so this is halfway too.
    # The Bold has no ‛, so there is nothing to go halfway to.
    FontConfig("Bookinsanity/Bookinsanity Semibold.otf", "mixed", source="Bookinsanity/Bookinsanity.otf", blend="Bookinsanity/Bookinsanity Bold.otf", style="serif", rebuild="‛", accent_left={"Ú": 0.03, "Ý": 0.0325, "ý": 0.025}),
    # The Bold Italic that was drawn is a Semibold, and says so in its names. Homebrewery slants the Bold instead.
    FontConfig("Bookinsanity/Bookinsanity Bold Italic.otf", "mixed", source="Bookinsanity/Bookinsanity Bold.otf", oblique=12, **BOOK_BOLD),
    FontConfig("Bookinsanity/Bookinsanity Semibold Italic.otf", "mixed", source="Bookinsanity/Bookinsanity Bold Italic.otf", slant=0.248, style="serif", accent_left={"Ý": 0.035, "ý": 0.025}),
    FontConfig("Scaly Sans/Scaly Sans.otf", "mixed", rebuild=SCALY, figures=FIGURES, accent_left={"É": 0.04}),
    FontConfig("Scaly Sans/Scaly Sans Italic.otf", "mixed", slant=0.156, rebuild=SCALY, figures=FIGURES, accent_left={"É": 0.03}, kerning=ITALIC_KERNING),
    FontConfig("Scaly Sans/Scaly Sans Bold.otf", "mixed", rebuild="¨", figures=FIGURES_BOLD),
    FontConfig("Scaly Sans/Scaly Sans Bold Italic.otf", "mixed", slant=0.156, rebuild=SCALY, figures=FIGURES_BOLD, accent_left={"Ý": 0.045}),
    FontConfig("Scaly Sans Caps/Scaly Sans Caps.otf", "smallcaps", rebuild=CAPS_SIGNS, cedilla="Scaly Sans/Scaly Sans.otf", **SISTER, **CAPS_ACUTE),
    FontConfig("Scaly Sans Caps/Scaly Sans Caps Italic.otf", "smallcaps", slant=0.2126, rebuild=CAPS_SIGNS, cedilla="Scaly Sans/Scaly Sans.otf", **SISTER, **CAPS_ACUTE),
    FontConfig("Scaly Sans Caps/Scaly Sans Caps Bold.otf", "smallcaps", cedilla="Scaly Sans/Scaly Sans Bold.otf", **CAPS_BOLD, **SISTER_BOLD),
    FontConfig("Scaly Sans Caps/Scaly Sans Caps Bold Italic.otf", "smallcaps", slant=0.2126, cedilla="Scaly Sans/Scaly Sans Bold.otf", **CAPS_BOLD, **SISTER_BOLD),
    FontConfig("Mr Eaves/Mr Eaves Small Caps.otf", **MR_EAVES),
    FontConfig(
        "Mr Eaves/Mr Eaves Small Caps Bold.otf",
        source="Mr Eaves/Mr Eaves Small Caps.otf",
        bold=MR_EAVES_BOLD,
        # accented letters are put together from the bold letters and accents
        **{**MR_EAVES, "rebuild": MR_EAVES["rebuild"] + ACCENTED},
        donors="".join(c for c in ACCENTED if c not in MR_EAVES["rebuild"]),
    ),
    FontConfig("Nodesto Caps Condensed/Nodesto Caps Condensed.otf", "smallcaps", style="wedge", rebuild="ÈÉèé˜", fit="Homebrewery/Nodesto Caps Condensed.woff2"),
    FontConfig("Nodesto Caps Condensed/NodestoCapsCondensed-Italic.otf", "smallcaps", slant=0.2126, style="wedge", rebuild="ÈÉèé˜", fit="Homebrewery/Nodesto Caps Condensed Italic.woff2"),
    FontConfig("Nodesto Caps Condensed/NodestoCapsCondensed-Bold.otf", "smallcaps", style="wedge", rebuild="ÈÉèé˜", fit="Homebrewery/Nodesto Caps Condensed Bold.woff2"),
    FontConfig("Nodesto Caps Condensed/NodestoCapsCondensed-Bold Italic.otf", "smallcaps", slant=0.2126, style="wedge", rebuild="ÈÉèé˜", fit="Homebrewery/Nodesto Caps Condensed Bold Italic.woff2"),
    FontConfig(
        "Nodesto Caps Condensed/Nodesto Caps Wide.otf",
        "smallcaps",
        style="wedge",
        source="Nodesto Caps Condensed/Nodesto Caps Condensed.otf",
        rebuild="ÈÉèé˜",
        fit="Homebrewery/Nodesto Caps Condensed.woff2",
        stretch=1.6,
        family="Nodesto Caps Wide",
    ),
    FontConfig("Zatanna Misdirection/Zatanna Misdirection.otf", "smallcaps", style="ink"),
    FontConfig("Zatanna Misdirection/Zatanna Misdirection Italic.otf", "smallcaps", slant=0.2126, style="ink"),
    FontConfig("Zatanna Misdirection/Zatanna Misdirection Bold.otf", "smallcaps", style="ink"),
    FontConfig("Zatanna Misdirection/Zatanna Misdirection Bold Italic.otf", "smallcaps", slant=0.2126, style="ink"),
    FontConfig("Solbera Imitation/Solbera Imitation.otf", "dropcaps", style="ornate", weights={"cap": (175, 40), "sc": (175, 40)}, hint_sizes=(8, 60), fit="Homebrewery/Solbera Imitation Tweak.woff2", superiors="Dungeon Drop Case/Dungeon Drop Case.otf"),
    FontConfig("Dungeon Drop Case/Dungeon Drop Case.otf", "mixed", style="ornate", weights={"cap": (92, 18), "lc": (66, 16)}, rebuild=ACCENTED_CAPS + ACCENTED_CAPS.lower() + "ÿß"),
)

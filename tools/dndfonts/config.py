"""Per-font settings. Everything not listed here is measured from the outlines."""

from dataclasses import dataclass, field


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
    # A weight nobody drew: build `source` instead, then widen every stroke by this
    # many units (OpenType outlines only).
    source: str = ""
    embolden: int = 0

    @property
    def upstream(self):
        """The file in sources/ this font is made from."""
        return self.source or self.path


ACCENTED_CAPS = "ÀÁÂÃÄÅÇÈÉÊËÌÍÎÏÑÒÓÔÕÖØÙÚÛÜÝ"
MR_EAVES = {"kind": "smallcaps", "style": "serif", "rebuild": "ÁÂÄÅÇÈÉÊËÍÎÏÑÒÓÔÖØÜß|", "remap": {"Þ": "þ", "þ": "Þ"}}

FONTS = (
    FontConfig("Bookinsanity/Bookinsanity.otf", "mixed", style="serif"),
    FontConfig("Bookinsanity/Bookinsanity Italic.otf", "mixed", slant=0.240, style="serif"),
    FontConfig("Bookinsanity/Bookinsanity Bold.otf", "mixed", style="serif"),
    FontConfig("Bookinsanity/Bookinsanity Bold Italic.otf", "mixed", slant=0.220, style="serif"),
    FontConfig("Scaly Sans/Scaly Sans.otf", "mixed", rebuild="¨"),
    FontConfig("Scaly Sans/Scaly Sans Italic.otf", "mixed", slant=0.156, rebuild="¨"),
    FontConfig("Scaly Sans/Scaly Sans Bold.otf", "mixed", rebuild="¨"),
    FontConfig("Scaly Sans/Scaly Sans Bold Italic.otf", "mixed", slant=0.156, rebuild="¨"),
    FontConfig("Scaly Sans Caps/Scaly Sans Caps.otf", "smallcaps"),
    FontConfig("Scaly Sans Caps/Scaly Sans Caps Italic.otf", "smallcaps", slant=0.2126),
    FontConfig("Scaly Sans Caps/Scaly Sans Caps Bold.otf", "smallcaps"),
    FontConfig("Scaly Sans Caps/Scaly Sans Caps Bold Italic.otf", "smallcaps", slant=0.2126),
    FontConfig("Mr Eaves/Mr Eaves Small Caps.otf", **MR_EAVES),
    FontConfig("Mr Eaves/Mr Eaves Small Caps Bold.otf", source="Mr Eaves/Mr Eaves Small Caps.otf", embolden=32, **MR_EAVES),
    FontConfig("Nodesto Caps Condensed/Nodesto Caps Condensed.otf", "smallcaps", style="wedge"),
    FontConfig("Nodesto Caps Condensed/NodestoCapsCondensed-Italic.otf", "smallcaps", slant=0.2126, style="wedge", rebuild="ÈÉèé"),
    FontConfig("Nodesto Caps Condensed/NodestoCapsCondensed-Bold.otf", "smallcaps", style="wedge", rebuild="ÈÉèé"),
    FontConfig("Nodesto Caps Condensed/NodestoCapsCondensed-Bold Italic.otf", "smallcaps", slant=0.2126, style="wedge", rebuild="ÈÉèé"),
    FontConfig("Zatanna Misdirection/Zatanna Misdirection.otf", "smallcaps", style="ink"),
    FontConfig("Zatanna Misdirection/Zatanna Misdirection Italic.otf", "smallcaps", slant=0.2126, style="ink"),
    FontConfig("Zatanna Misdirection/Zatanna Misdirection Bold.otf", "smallcaps", style="ink"),
    FontConfig("Zatanna Misdirection/Zatanna Misdirection Bold Italic.otf", "smallcaps", slant=0.2126, style="ink"),
    FontConfig("Solbera Imitation/Solbera Imitation.otf", "dropcaps", style="ornate", weights={"cap": (175, 40), "sc": (175, 40)}, hint_sizes=(8, 60)),
    FontConfig("Dungeon Drop Case/Dungeon Drop Case.otf", "mixed", style="ornate", weights={"cap": (92, 18), "lc": (66, 16)}, rebuild=ACCENTED_CAPS + ACCENTED_CAPS.lower() + "ÿß"),
)

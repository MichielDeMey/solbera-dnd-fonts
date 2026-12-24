"""Extend one upstream font to the whole character set."""

from . import charset as C, marks as M
from .blend import name_semibold
from .bold import name_bold
from .compose import Composer, Glyph
from .features import correct_kerning, extend_kerning, feature_source, has_kerning, install, kerning, mark_class
from .geometry import Path, move, skew
from .source import Source
from .spacing import bar_kerning, room_kerning
from .symbols import Symbols
from .writer import Writer


def build_font(sources, config, target):
    source = Source(sources, config)
    composer = Composer(source)
    symbols = Symbols(source, composer)
    composer.symbols = symbols
    writer = Writer(source)
    slant = config.slant
    lean = lambda path: skew(path, slant) if slant else path
    lean_point = lambda p: ((p[0] + p[1] * slant) * config.stretch + p[1] * config.lean, p[1])

    def anchors(glyph):
        """Where marks attach, a tie over two letters included."""
        points = dict(glyph.anchors)
        for side in ("top", "bottom"):
            points[f"join_{side}"] = glyph.advance, points[side][1]
        return {k: lean_point(p) for k, p in points.items()}

    for char in source.changed:
        writer.add(source.cmap[ord(char)], lean(source.path(char)), source.advance(char), ord(char))

    # Shapes are all taken from upstream outlines before any glyph is written.
    letters, missing = {}, []
    for char in C.LETTERS:
        glyph = composer.letter(char)
        if glyph is None:
            missing.append(char)
        else:
            letters[char] = glyph
    signs = {}
    wanted = [*C.FIGURES, *C.ASCII_SYMBOLS, *C.SYMBOLS, *C.MODIFIERS, *C.RAISED, *C.SUPERIORS, *C.INFERIORS, *C.FRACTIONS]
    for char in wanted:
        if source.has(char):
            continue
        made = symbols.build(char)
        if made is None:
            missing.append(char)
        else:
            signs[char] = made

    names, bases, inherits = {}, {}, {}
    for char, glyph in letters.items():
        twin = names.get(char.upper()) if config.kind == "dropcaps" and len(char.upper()) == 1 else None
        if source.has(char):
            names[char] = source.cmap[ord(char)]
        elif twin and _same(glyph, letters[char.upper()]):
            # drop caps draw both cases alike; share the outline
            names[char] = writer.cmap[ord(char)] = twin
        else:
            names[char] = writer.add(writer.name_for(char), lean(glyph.path), glyph.advance, ord(char))
        bases.setdefault(names[char], anchors(glyph))
        if glyph.base and glyph.base != char and source.has(glyph.base):
            inherits[names[char]] = source.cmap[ord(glyph.base)]
    for char, (path, advance) in signs.items():
        names[char] = writer.add(writer.name_for(char), lean(path), advance, ord(char))
        if char == "◌":
            bases[names[char]] = anchors(Glyph(path, advance, anchors=composer.anchors("o", source.small, path)))

    _spaces(source, writer, names)
    oldstyle = {}
    for char, (path, advance) in source.figures.items():
        old = source.cmap[ord(char)]
        oldstyle[writer.add(old + ".lf", lean(path), advance, ord(char))] = old

    # Combining marks: one set, drawn at the height of the small letters
    small, table = source.small, source.small_marks
    half = small.w("o") / 2
    marks = {}
    for char in C.COMBINING:
        code = ord(char)
        kind = mark_class(code)
        o = composer.letter("o")
        joins = kind.startswith("join_")
        y = o.anchors[kind.removeprefix("join_")][1]
        x = 0 if joins else -half
        shape = move(table[code], x, y)
        name = writer.add(writer.name_for(char), lean(shape), 0, code)
        b = shape.bounds
        stack = (x, b[3] - 0.45 * table["gap"]) if kind == "top" else (x, b[1] + 0.35 * table["gap"])
        marks[name] = (kind, lean_point((x, y)), lean_point(stack))

    # Alternates reached through features
    dotless = {}
    if small.kind == "lc":
        for char in ("i", "j", "ɨ", "ɉ", "ʝ", "į", "ị", "ḭ"):
            bare = {"i": "ı", "j": "ȷ"}.get(char)
            if bare:
                dotless[names[char]] = names[bare]
                continue
            parts = C.decompose(char)
            glyph = composer.letter(char, dotted=False) if not parts else _bare_accented(composer, char, *parts)
            name = writer.add(names[char] + ".dotless", lean(glyph.path), glyph.advance)
            dotless[names[char]] = name
            bases[name] = anchors(glyph)
    dotted_i = None
    if small.kind == "sc":
        # Small capitals show i without its dot; Turkish and its relatives need it back
        glyph = composer.accented("i", "i", [M.DOT])
        name = writer.add("i.dotted", lean(glyph.path), glyph.advance)
        bases[name] = anchors(glyph)
        dotted_i = (names["i"], name)
        inherits[name] = names["i"]
    romanian = {names[a]: names[b] for a, b in zip("ŞşŢţ", "ȘșȚț")}
    marshallese = {}
    for char in "ĻļŅņ":
        base = C.decompose(char)[0]
        letter = composer.letter(base)
        x, y = letter.anchors["bottom"]
        from .compose import join
        path = join(letter.path, move(composer.marks_of(letter.case)[M.CEDILLA], x, y))
        name = writer.add(names[char] + ".loclMAH", lean(path), letter.advance)
        bases[name] = dict(bases[names[char]])
        marshallese[names[char]] = name
        inherits[name] = names[base]
    catalan = None
    if "·" in names or source.has("·"):
        dot = names.get("·") or source.cmap[0xB7]
        path, advance = symbols.catalan_dot()
        narrow = writer.add("periodcentered.loclCAT", lean(path), advance)
        catalan = (dot, narrow, [names["l"], names["L"]] if names["l"] != names["L"] else [names["l"]])

    # Capitals that reach out to the left, for the margin, make room for it inside a word
    reach = {}
    if config.kind == "dropcaps" and source.fit:
        for name in {names[c] for c in letters}:
            reach.setdefault(-min(0, round(writer.widths[name][1])), []).append(name)

    before = sorted({names[c] for c in names} | set(bases) | {source.cmap[32]}) if reach else []

    if config.stretch != 1 or config.oblique:
        writer.reshape(config.stretch, config.lean)
    writer.finish_glyphs()
    font = writer.font

    # The tight spacing of the small-cap fonts leaves some pairs without any room
    room = ()
    if config.kind != "dropcaps" and source.fit:
        chars = [c for c in [*letters, *C.FIGURES, *C.ASCII_SYMBOLS, *C.PUNCTUATION] if c in names or source.has(c)]
        families = {names.get(c) or source.cmap[ord(c)]: None for c in chars}
        families = {name: {name} for name in families if name not in inherits}
        for name, base in inherits.items():
            families[base].add(name)
        room = room_kerning(font.getGlyphSet(), families, font["head"].unitsPerEm, config.stretch)
    install(font, feature_source(marks, bases, dotless, romanian, dotted_i, marshallese, catalan, oldstyle, reach, before, room))
    if config.kerning:
        correct_kerning(font, {tuple(source.cmap[ord(c)] for c in pair): units for pair, units in config.kerned.items()})
    relatives = {}
    if not config.fit:  # there the kerning is measured, letter by letter
        named = lambda char: names[char] if char in names else source.cmap[ord(char)]
        relatives = {names[char]: (named(left), named(right)) for char, (left, right) in C.KERNED_LIKE.items() if char in names and not source.has(char) and names[char] not in inherits}
    extend_kerning(font, inherits, relatives)
    if relatives and has_kerning(font):
        others = [names[c] if c in names else source.cmap[ord(c)] for c in [*C.LETTERS, *C.FIGURES, *C.ASCII_SYMBOLS, *C.PUNCTUATION] if c in names or source.has(c)]
        correct_kerning(font, bar_kerning(font.getGlyphSet(), lambda a, b: kerning(font, a, b), relatives, others, font["head"].unitsPerEm))
    if config.bold:
        name_bold(font)
    if config.blend:
        name_semibold(font)
    if config.family:
        writer.rename(config.family)
    if config.oblique:
        writer.make_italic(config.oblique)
    writer.finish_metrics()
    writer.finish_names()
    writer.save(target)
    return missing


def _same(a, b):
    close = lambda p, q: all(abs(x - y) < 1 for x, y in zip(p, q))
    return a is not b and abs(a.advance - b.advance) < 1 and close(a.path.bounds, b.path.bounds) and abs(a.path.area - b.path.area) < 50


def _bare_accented(composer, char, base, marks):
    letter = composer.letter(base, dotted=False)
    held = composer.cache.get((base, True))
    composer.cache[(base, True)] = letter
    glyph = composer.accented(char, base, marks)
    composer.cache[(base, True)] = held
    return glyph


def _spaces(source, writer, names):
    upm = source.font["head"].unitsPerEm
    space = source.advance(" ") if source.has(" ") else round(0.25 * upm)
    for code, width in C.SPACES.items():
        char = chr(code)
        if source.has(char) or code in writer.cmap:
            continue
        if width is None:
            donor = {0xAD: "-", 0x2011: "-", 0xA0: " "}[code]
            if ord(donor) in writer.cmap:
                writer.cmap[code] = writer.cmap[ord(donor)]
            continue
        if isinstance(width, str):
            advance = source.advance(width) if source.has(width) else space
        else:
            advance = width * upm
        writer.add(writer.name_for(char), Path(), advance, code)

"""OpenType layout: mark positioning, language forms and inherited kerning."""

import copy

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.otlLib.builder import buildPairPosGlyphsSubtable
from fontTools.ttLib.tables import otTables
from fontTools.ttLib.tables.otBase import ValueRecord

from .compose import BELOW, OVERLAY

CLASSES = {"top": "TOP", "bottom": "BOTTOM", "ogonek": "OGONEK", "horn": "HORN", "center": "CENTER", "join_top": "JOIN_TOP", "join_bottom": "JOIN_BOTTOM"}
DOTTED_I = ("TRK", "AZE", "CRT", "KAZ", "TAT", "KRK", "GAG")  # languages that tell i and ı apart


def mark_class(code):
    if code == 0x328:
        return "ogonek"
    if code == 0x31B:
        return "horn"
    if 0x35C <= code <= 0x361:  # over or under the join of two letters
        return "join_bottom" if code in BELOW else "join_top"
    if code in OVERLAY:
        return "center"
    return "bottom" if code in BELOW or code == 0x327 else "top"


def _anchor(point):
    return f"<anchor {round(point[0])} {round(point[1])}>"


def feature_source(marks, bases, dotless, romanian, dotted_i, mah, catalan, oldstyle, reach, before, room=()):
    """`marks`: {glyph: (class, attach, stack)}; `bases`: {glyph: {class: point}}."""
    out = ["languagesystem DFLT dflt;", "languagesystem latn dflt;"]
    languages = []
    if romanian:
        languages += ["ROM", "MOL"]
    if dotted_i:
        languages += DOTTED_I
    if mah:
        languages.append("MAH")
    if catalan:
        languages.append("CAT")
    out += [f"languagesystem latn {tag};" for tag in languages]

    above = " ".join(g for g, (c, _, _) in marks.items() if c in ("top", "join_top"))
    below = " ".join(g for g, (c, _, _) in marks.items() if c in ("bottom", "ogonek", "join_bottom"))
    if dotless:
        plain, bare = " ".join(dotless), " ".join(dotless.values())
        out.append(f"""@DOTTED = [{plain}]; @DOTLESS = [{bare}]; @ABOVE = [{above}]; @BELOW = [{below}];
lookup dotless {{ sub @DOTTED by @DOTLESS; }} dotless;
feature ccmp {{
  sub @DOTTED' lookup dotless @ABOVE;
  sub @DOTTED' lookup dotless @BELOW @ABOVE;
  sub @DOTTED' lookup dotless @BELOW @BELOW @ABOVE;
}} ccmp;""")
    if languages:
        out.append("feature locl {")
        out.append("  script latn;")
        if romanian:
            subs = " ".join(f"sub {a} by {b};" for a, b in romanian.items())
            out.append(f"  language ROM; lookup romanian {{ {subs} }} romanian;")
            out.append("  language MOL; lookup romanian;")
        if dotted_i:
            first, *rest = DOTTED_I
            out.append(f"  language {first}; lookup dotted_i {{ sub {dotted_i[0]} by {dotted_i[1]}; }} dotted_i;")
            out += [f"  language {tag}; lookup dotted_i;" for tag in rest]
        if mah:
            subs = " ".join(f"sub {a} by {b};" for a, b in mah.items())
            out.append(f"  language MAH; lookup marshallese {{ {subs} }} marshallese;")
        if catalan:
            dot, narrow, letters = catalan
            for index, letter in enumerate(letters):
                body = f"sub {letter} {dot}' {letter} by {narrow};"
                out.append(("  language CAT; " if index == 0 else "  ") + body)
        out.append("} locl;")
    if dotted_i:
        out.append(f"feature ss01 {{ sub {dotted_i[0]} by {dotted_i[1]}; }} ss01;")

    if oldstyle:
        out.append(f"feature onum {{ {' '.join(f'sub {a} by {b};' for a, b in oldstyle.items())} }} onum;")

    for glyph, (kind, attach, _) in marks.items():
        out.append(f"markClass {glyph} {_anchor(attach)} @{CLASSES[kind]};")
    reach = {k: v for k, v in reach.items() if k}
    if reach:
        out.append(f"@BEFORE = [{' '.join(before)}];\nfeature kern {{ lookupflag IgnoreMarks;")
        out += [f"  pos @BEFORE [{' '.join(sorted(glyphs))}] {room};" for room, glyphs in sorted(reach.items())]
        out.append("} kern;")
    if room:
        out.append("feature kern { lookupflag IgnoreMarks;")
        out += [f"  pos [{' '.join(first)}] [{' '.join(second)}] {value};" for first, second, value in room]
        out.append("} kern;")
    out.append("feature mark {")
    for kind, name in CLASSES.items():
        if not any(c == kind for c, _, _ in marks.values()):
            continue
        out.append(f"  lookup mark_{kind} {{")
        out += [f"    pos base {glyph} {_anchor(points[kind])} mark @{name};" for glyph, points in bases.items() if kind in points]
        out.append(f"  }} mark_{kind};")
    out.append("} mark;")
    out.append("feature mkmk {")
    for kind in ("top", "bottom"):
        members = [(g, s) for g, (c, _, s) in marks.items() if c == kind or (kind == "bottom" and c == "ogonek")]
        own = " ".join(g for g, (c, _, _) in marks.items() if c == kind)
        out.append(f"  lookup mkmk_{kind} {{ lookupflag UseMarkFilteringSet [{own}];")
        out += [f"    pos mark {glyph} {_anchor(stack)} mark @{CLASSES[kind]};" for glyph, stack in members]
        out.append(f"  }} mkmk_{kind};")
    out.append("} mkmk;")
    out.append(f"table GDEF {{ GlyphClassDef [{' '.join(bases)}], , [{' '.join(marks)}], ; }} GDEF;")
    return "\n".join(out)


def install(font, source):
    """Compile the features, keeping the kerning the font came with."""
    old = font["GPOS"] if "GPOS" in font else None
    for tag in ("GDEF", "GSUB", "GPOS"):
        if tag in font:
            del font[tag]
    addOpenTypeFeaturesFromString(font, source)
    if old is not None and old.table.LookupList:
        _merge(font["GPOS"].table, old.table)


def _merge(new, old):
    shift = len(new.LookupList.Lookup)
    new.LookupList.Lookup.extend(old.LookupList.Lookup)
    new.LookupList.LookupCount = len(new.LookupList.Lookup)
    kern = sorted({i for r in old.FeatureList.FeatureRecord if r.FeatureTag == "kern" for i in r.Feature.LookupListIndex})
    record = otTables.FeatureRecord()
    record.FeatureTag = "kern"
    record.Feature = otTables.Feature()
    record.Feature.FeatureParams = None
    record.Feature.LookupListIndex = [i + shift for i in kern]
    record.Feature.LookupCount = len(kern)
    features = new.FeatureList.FeatureRecord
    features.insert(0, record)  # "kern" sorts before "mark" and "mkmk"
    new.FeatureList.FeatureCount = len(features)
    for script in new.ScriptList.ScriptRecord:
        systems = [script.Script.DefaultLangSys, *(r.LangSys for r in script.Script.LangSysRecord)]
        for system in systems:
            if system:
                system.FeatureIndex = [0, *(i + 1 for i in system.FeatureIndex)]
                system.FeatureCount = len(system.FeatureIndex)


def has_kerning(font):
    return any(lookup.LookupType == 2 for lookup in font["GPOS"].table.LookupList.Lookup)


def kerning(font, first, second):
    """What the font adds between two glyphs. The first table that knows the first glyph decides."""
    for lookup in font["GPOS"].table.LookupList.Lookup:
        for table in lookup.SubTable if lookup.LookupType == 2 else ():
            if first not in table.Coverage.glyphs:
                continue
            if table.Format == 1:
                for record in table.PairSet[table.Coverage.glyphs.index(first)].PairValueRecord:
                    if record.SecondGlyph == second:
                        return record.Value1.XAdvance if record.Value1 else 0
                continue
            record = table.Class1Record[table.ClassDef1.classDefs.get(first, 0)].Class2Record[table.ClassDef2.classDefs.get(second, 0)]
            return getattr(record.Value1, "XAdvance", 0) if record.Value1 else 0
    return 0


def correct_kerning(font, pairs):
    """Put `pairs`, {(first, second): units}, before the kerning the font came with, so that they win."""
    if not pairs:
        return
    lookup = next(l for l in font["GPOS"].table.LookupList.Lookup if l.LookupType == 2)
    values = {}
    for pair, units in pairs.items():
        record = ValueRecord()
        record.XAdvance = units
        values[pair] = record, None
    lookup.SubTable.insert(0, buildPairPosGlyphsSubtable(values, font.getReverseGlyphMap(), valueFormat1=4, valueFormat2=0))
    lookup.SubTableCount = len(lookup.SubTable)


def extend_kerning(font, inherits, relatives):
    """Kern each new glyph like the letter it is built on. `inherits`: {new: donor}.

    `relatives`: {new: (donor, donor)}, for one whose left side and right side are like those of two letters.
    """
    if "GPOS" not in font or not font["GPOS"].table.LookupList:
        return
    order = font.getReverseGlyphMap()
    # who kerns like a letter on its left side, as the second of a pair, and on its right side
    lefts, rights = {}, {}
    for glyph, (left, right) in (relatives | {glyph: (donor, donor) for glyph, donor in inherits.items()}).items():
        lefts.setdefault(left, []).append(glyph)
        rights.setdefault(right, []).append(glyph)
    for lookup in font["GPOS"].table.LookupList.Lookup:
        if lookup.LookupType != 2:
            continue
        already = {g for t in lookup.SubTable for g in t.Coverage.glyphs}
        for table in lookup.SubTable:
            glyphs = list(table.Coverage.glyphs)
            if table.Format == 1:
                sets = dict(zip(glyphs, table.PairSet))
                for pairs in sets.values():
                    seen = {r.SecondGlyph for r in pairs.PairValueRecord}
                    for record in list(pairs.PairValueRecord):
                        for glyph in lefts.get(record.SecondGlyph, ()):
                            if glyph not in seen:
                                clone = copy.deepcopy(record)
                                clone.SecondGlyph = glyph
                                pairs.PairValueRecord.append(clone)
                                seen.add(glyph)
                    pairs.PairValueRecord.sort(key=lambda r: order[r.SecondGlyph])
                    pairs.PairValueCount = len(pairs.PairValueRecord)
                for donor in glyphs:
                    for glyph in rights.get(donor, ()):
                        if glyph not in already:
                            sets[glyph] = copy.deepcopy(sets[donor])
                ordered = sorted(sets, key=order.get)
                table.Coverage.glyphs = ordered
                table.PairSet = [sets[g] for g in ordered]
                table.PairSetCount = len(ordered)
            elif table.Format == 2:
                first, second = table.ClassDef1.classDefs, table.ClassDef2.classDefs
                for donor in glyphs:
                    for glyph in rights.get(donor, ()):
                        if glyph not in already:
                            table.Coverage.glyphs.append(glyph)
                            if donor in first:
                                first[glyph] = first[donor]
                table.Coverage.glyphs.sort(key=order.get)
                known = set(second)
                for donor in known:
                    for glyph in lefts.get(donor, ()):
                        if glyph not in known:
                            second[glyph] = second[donor]

"""Build Stainless: a monospace font that spots Rust and hides it.

The font, on its own, works out which lines are sentences, then looks for Rust in the
other lines, between backticks in sentences, and in single words. For each such search it:
  1. puts an invisible marker after every character,
  2. walks a state machine along the text, leaving its state in each marker,
  3. if the text turned out to be Rust, sends that news back to the first character,
  4. folds every marker into its character, which comes out normal or hidden.
"""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from fontTools import subset
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import otTables as ot

from automaton import ACCEPT, ALPHABET, OTHER, merge, one_machine, pack
from rules import CODE_START, PROSE, RUST, SHARED, SURELY_PROSE, WORDS

HERE = Path(__file__).parent
SOURCE = HERE / "source/JetBrainsMono-Regular.ttf"
KEEP = [*range(0x20, 0x7F), *range(0xA0, 0x180), *range(0x2010, 0x2028), 0x2030, 0x2039, 0x203A,
        0x20AC, 0x2122, *range(0x2190, 0x2194), 0x2212, 0x2260, 0x2264, 0x2265, *range(0x2500, 0x25A0)]

STYLES = {"Redacted": None, "Blank": "ss01", "Tofu": "ss02", "Mosaic": "ss03", "Grawlix": "ss04", "Ruby": "ss05"}
ZERO = "ss10"  # zero tolerance
GRAWLIX = "@#$%&!*?"
PHRASE = "# rewrite it in Ruby "


def coverage(glyphs):
    c = ot.Coverage(); c.glyphs = list(glyphs)
    return c


class Rules:
    """Collects GSUB lookups in the order they run, and the features that switch them on."""

    def __init__(self, order):
        self.lookups, self.features, self.order = [], {}, order

    def add(self, kind, subtables, *features):
        lookup = ot.Lookup()
        lookup.LookupType, lookup.LookupFlag, lookup.SubTable = kind, 0, subtables
        lookup.SubTableCount = len(subtables)
        self.lookups.append(lookup)
        for f in features: self.features.setdefault(f, []).append(len(self.lookups) - 1)
        return len(self.lookups) - 1

    def sort(self, glyphs):
        return sorted(set(glyphs), key=self.order.__getitem__)

    def single(self, mapping, *features):
        st = ot.SingleSubst(); st.mapping = dict(mapping)
        return self.add(1, [st], *features)

    def context(self, before, now, after, lookup=None, at=0):
        """One chaining rule. Without a lookup it matches and does nothing, which stops later rules."""
        st = ot.ChainContextSubst(); st.Format = 3
        st.BacktrackCoverage = [coverage(self.sort(g)) for g in reversed(before)]
        st.InputCoverage = [coverage(self.sort(g)) for g in now]
        st.LookAheadCoverage = [coverage(self.sort(g)) for g in after]
        st.BacktrackGlyphCount, st.InputGlyphCount, st.LookAheadGlyphCount = len(before), len(now), len(after)
        st.SubstLookupRecord = [record(at, lookup)] if lookup is not None else []
        st.SubstCount = len(st.SubstLookupRecord)
        return st

    def table(self):
        gsub = ot.GSUB(); gsub.Version = 0x00010000
        gsub.LookupList = ot.LookupList()
        gsub.LookupList.Lookup, gsub.LookupList.LookupCount = self.lookups, len(self.lookups)
        gsub.FeatureList = ot.FeatureList(); gsub.FeatureList.FeatureRecord = []
        for tag in sorted(self.features):
            r = ot.FeatureRecord(); r.FeatureTag, r.Feature = tag, ot.Feature()
            r.Feature.FeatureParams = None
            r.Feature.LookupListIndex = sorted(set(self.features[tag]))
            r.Feature.LookupCount = len(r.Feature.LookupListIndex)
            gsub.FeatureList.FeatureRecord.append(r)
        gsub.FeatureList.FeatureCount = len(self.features)
        gsub.ScriptList = ot.ScriptList(); gsub.ScriptList.ScriptRecord = []
        for tag in ("DFLT", "latn"):
            s = ot.ScriptRecord(); s.ScriptTag, s.Script = tag, ot.Script()
            lang = s.Script.DefaultLangSys = ot.DefaultLangSys()
            lang.ReqFeatureIndex, lang.LookupOrder = 0xFFFF, None
            lang.FeatureIndex = list(range(len(self.features))); lang.FeatureCount = len(lang.FeatureIndex)
            s.Script.LangSysRecord, s.Script.LangSysCount = [], 0
            gsub.ScriptList.ScriptRecord.append(s)
        gsub.ScriptList.ScriptCount = 2
        out = newTable("GSUB"); out.table = gsub
        return out


def record(at, lookup):
    r = ot.SubstLookupRecord(); r.SequenceIndex, r.LookupListIndex = at, lookup
    return r


def machine_lookup(rules, machine, state_glyphs, set_state, glyphs_of):
    """The step function: <state marker> <character> <blank marker> -> write the next state."""
    classes, table, _, start = machine
    subtables = []
    for k, chars in enumerate(classes):
        glyphs = [g for ch in chars for g in glyphs_of[ch]]
        column = [row[k] for row in table]
        usual = Counter(column).most_common(1)[0][0]
        special = [(s, t) for s, t in enumerate(column) if t != usual]
        if special:
            st = ot.ChainContextSubst(); st.Format = 2
            st.Coverage = coverage(rules.sort(glyphs))
            st.BacktrackClassDef, st.InputClassDef, st.LookAheadClassDef = (ot.ClassDef() for _ in range(3))
            st.BacktrackClassDef.classDefs = {state_glyphs[s]: i + 1 for i, (s, _) in enumerate(special)}
            st.InputClassDef.classDefs = {**{g: 1 for g in glyphs}, "blank": 2}
            st.LookAheadClassDef.classDefs = {}
            group = ot.ChainSubClassSet(); group.ChainSubClassRule = []
            for i, (_, target) in enumerate(special):
                r = ot.ChainSubClassRule()
                r.Backtrack, r.Input, r.LookAhead = [i + 1], [2], []
                r.BacktrackGlyphCount, r.InputGlyphCount, r.LookAheadGlyphCount = 1, 2, 0
                r.SubstLookupRecord, r.SubstCount = [record(1, set_state[target])], 1
                group.ChainSubClassRule.append(r)
            group.ChainSubClassRuleCount = len(special)
            st.ChainSubClassSet, st.ChainSubClassSetCount = [None, group, None], 3
            subtables.append(st)
        subtables.append(rules.context([state_glyphs[:len(table)]], [glyphs, ["blank"]], [], set_state[usual], 1))
        subtables.append(rules.context([], [glyphs, ["blank"]], [], set_state[table[start][k]], 1))
    return subtables


def outline(boxes):
    pen = TTGlyphPen(None)
    for x0, y0, x1, y1, clockwise in boxes:
        pts = [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]
        if not clockwise: pts.reverse()
        pen.moveTo(pts[0])
        for p in pts[1:]: pen.lineTo(p)
        pen.closePath()
    return pen.glyph()


def mosaic(font, glyph, cols=2, rows=3, fine=8, bottom=-150, size=300):
    """The glyph as a few squares, each as big as the ink it stands for."""
    pen = DecomposingRecordingPen(font.getGlyphSet())
    font.getGlyphSet()[glyph].draw(pen)
    edges, at, first = [], None, None
    for op, args in pen.value:
        if op == "moveTo": at = first = args[0]
        elif op == "lineTo": edges.append((at, args[0])); at = args[0]
        elif op == "qCurveTo":
            offs, end = args[:-1], args[-1]
            if end is None: raise ValueError("contour without an on-curve point")
            for i, c in enumerate(offs):
                to = end if i == len(offs) - 1 else ((c[0] + offs[i+1][0]) / 2, (c[1] + offs[i+1][1]) / 2)
                a = at
                for n in range(1, 5):
                    t = n / 4
                    p = tuple((1-t)**2 * a[j] + 2*t*(1-t) * c[j] + t*t * to[j] for j in (0, 1))
                    edges.append((at, p)); at = p
        elif op == "closePath": edges.append((at, first))
    def inside(x, y):
        turns = 0
        for (x0, y0), (x1, y1) in edges:
            if (y0 <= y) != (y1 <= y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0): turns += 1 if y1 > y0 else -1
        return turns != 0
    boxes, mid = [], size // 2
    for r in range(rows):
        for c in range(cols):
            x, y = c * size, bottom + r * size
            ink = sum(inside(x + (i + .5) * size / fine, y + (j + .5) * size / fine)
                      for i in range(fine) for j in range(fine)) / fine**2
            half = 150 if ink > .35 else 115 if ink > .2 else 80  # only three sizes, so less can be guessed
            if ink > .04: boxes.append((x + mid - half, y + mid - half, x + mid + half, y + mid + half, True))
    return outline(boxes)


def base_font():
    font = TTFont(SOURCE)
    options = subset.Options(layout_features=[], hinting=False, notdef_outline=True, glyph_names=True,
                             name_IDs=["*"], legacy_kern=False, drop_tables=["GSUB", "GPOS", "GDEF", "DSIG", "FFTM", "PfEd"])
    s = subset.Subsetter(options); s.populate(unicodes=KEEP); s.subset(font)
    for tag in ("GSUB", "GPOS", "GDEF"):
        if tag in font: del font[tag]
    for t in font["cmap"].tables:
        if 0xA0 in t.cmap: t.cmap[0xA0] = t.cmap[0x20]  # editors draw spaces with this one
    return font


def build(style, prose, machines, zero, words):
    font = base_font()
    glyf, hmtx, cmap = font["glyf"], font["hmtx"], font.getBestCmap()
    width = hmtx["a"][0]
    base = [g for g in font.getGlyphOrder() if g != ".notdef"]
    base = [g for g in base if g in set(cmap.values())]
    ascii_glyph = {ch: cmap[ord(ch)] for ch in ALPHABET if ch != OTHER}
    glyphs_of = {ch: [g] for ch, g in ascii_glyph.items()}
    glyphs_of[OTHER] = [g for g in base if g not in ascii_glyph.values()]

    def new(name, glyph=None, advance=width):
        glyf[name] = glyph or outline([])
        if hasattr(glyf[name], "recalcBounds"): glyf[name].recalcBounds(glyf)
        hmtx[name] = (advance, getattr(glyf[name], "xMin", 0) or 0)
        return name

    def alias(name, of):
        pen = TTGlyphPen(font.getGlyphSet()); pen.addComponent(of, (1, 0, 0, 1, 0, 0))
        return new(name, pen.glyph())

    # Markers. "hide" doubles as the state for "this is Rust, whatever follows".
    count = max(len(m[1]) for m in [prose, *machines, *zero, *words])
    states = [new("hide", advance=0)] + [new(f"state{i}", advance=0) for i in range(1, count)]
    new("blank", advance=0); new("show", advance=0)

    # Hidden characters. Each remembers its character until a style is applied.
    bar = outline([(-40, -170, width + 40, 800, True)])  # overlaps its neighbours, or thin seams show
    hidden = {g: new(f"{g}.hid", outline([]) if g == "space" else bar) for g in ascii_glyph.values()}
    for g in glyphs_of[OTHER]: hidden[g] = "other.hid"
    new("other.hid", bar)
    ink = [g for g in dict.fromkeys(hidden.values()) if g != "space.hid"]

    # Where sentences wait while the rest of the text is judged. Never drawn.
    new_aside = {g: new(f"{g}.aside") for g in base}

    new("tofu", outline([(70, 0, 530, 730, True), (120, 50, 480, 680, False)]))
    for g in ascii_glyph.values():
        if g != "space": new(f"{g}.mosaic", mosaic(font, g))
    new("other.mosaic", mosaic(font, ascii_glyph["e"]))
    curses = [alias(f"curse{i}", ascii_glyph[ch]) for i, ch in enumerate(GRAWLIX)]
    phrase = [new(f"ruby{i}") if ch == " " else alias(f"ruby{i}", ascii_glyph[ch]) for i, ch in enumerate(PHRASE)]

    font.setGlyphOrder(list(glyf.glyphOrder))
    rules = Rules({g: i for i, g in enumerate(glyf.glyphOrder)})

    set_state = [rules.single({"blank": g}) for g in states]
    any_ink = rules.sort(ink); any_hidden = [*any_ink, "space.hid"]
    write = [rules.single({g: p for g in any_hidden}) for p in phrase]
    next_curse = rules.single({c: curses[(i + 1) % len(curses)] for i, c in enumerate(curses)})

    aside = {g: new_aside[g] for g in base}
    steps = {}

    def run(machine, result, feature="ccmp", breaks=()):
        """Run one machine over the text and turn what it matches into result[character].
        Characters in `breaks` stay out of it, so what lies between them is judged alone."""
        _, table, ends, _ = machine
        seen = [g for g in base if g not in breaks]
        marked = ot.MultipleSubst(); marked.mapping = {g: [g, "blank"] for g in seen}
        rules.add(2, [marked], feature)
        key = id(machine)
        if key not in steps: steps[key] = machine_lookup(rules, machine, states, set_state, glyphs_of)
        rules.add(6, steps[key], feature)
        # Patterns that end in $ count only when the text stops there.
        last = [states[s] for s in ends if s != ACCEPT]
        if last:
            to_hide = rules.single({g: "hide" for g in last})
            rules.add(6, [rules.context([], [last], [seen]), rules.context([], [last], [], to_hide)], feature)
        others = states[1:len(table)]
        back = ot.ReverseChainSingleSubst(); back.Format = 1
        back.Coverage = coverage(rules.sort(others)); back.Substitute = ["hide"] * len(others)
        back.BacktrackCoverage, back.BacktrackGlyphCount = [], 0
        back.LookAheadCoverage = [coverage(rules.sort(seen)), coverage(["hide"])]; back.LookAheadGlyphCount = 2
        back.GlyphCount = len(others)
        rules.add(8, [back], feature)
        rules.single({g: "show" for g in others}, feature)
        fold = ot.LigatureSubst(); fold.ligatures = {}
        for g in seen:
            fold.ligatures[g] = []
            for marker, folded in (("hide", result[g]), ("show", g)):
                lig = ot.Ligature(); lig.LigGlyph, lig.Component, lig.CompCount = folded, [marker], 2
                fold.ligatures[g].append(lig)
        rules.add(4, [fold], feature)

    tick, space = ascii_glyph["`"], ascii_glyph[" "]
    back_again = {a: g for g, a in aside.items()}
    # Sentences step aside while whole lines are judged, then trade places with them
    # while the text between backticks is judged. Last come single words.
    run(prose, aside)
    for machine in machines: run(machine, hidden)
    for machine in zero: run(machine, hidden, ZERO)
    rules.single({**aside, **back_again}, "ccmp")
    run(prose, aside, breaks=[tick])
    for machine in machines: run(machine, hidden, breaks=[tick])
    rules.single(back_again, "ccmp")
    for machine in words: run(machine, hidden, breaks=[tick, space])

    def apply(name, *features):
        if name == "Blank": rules.single({g: "space.hid" for g in any_ink}, *features)
        if name == "Tofu": rules.single({g: "tofu" for g in any_ink}, *features)
        if name == "Mosaic": rules.single({g: g.replace(".hid", ".mosaic") for g in any_ink}, *features)
        if name == "Grawlix":
            rules.single({g: curses[i * 5 % len(curses)] for i, g in enumerate(any_ink)}, *features)
            rules.add(6, [rules.context([[c]], [[c]], [], next_curse) for c in curses], *features)
        if name == "Ruby":
            steps = [rules.context([[p]], [any_hidden], [], write[(i + 1) % len(phrase)]) for i, p in enumerate(phrase)]
            rules.add(6, steps + [rules.context([], [any_ink], [], write[0])], *features)

    if style == "Redacted":
        for name, tag in STYLES.items():
            if tag: apply(name, tag)
    else:
        apply(style, "ccmp", ZERO)
    font["GSUB"] = rules.table()

    # Names shown in font menus and feature lists.
    family = "Stainless" if style == "Redacted" else f"Stainless {style}"
    names = font["name"]
    keep = [(r.platformID, r.platEncID, r.langID, str(r)) for r in names.names if r.nameID in (0,)][:1]
    licence = names.getDebugName(13)
    names.names = []
    def name(i, text): names.setName(text, i, 3, 1, 0x409)
    name(0, keep[0][3] if keep else "Copyright 2020 The JetBrains Mono Project Authors")
    for i, text in ((1, family), (2, "Regular"), (3, f"1.0;{family}"), (4, family), (5, "Version 1.000"),
                    (6, family.replace(" ", "") + "-Regular"), (13, licence), (14, "https://scripts.sil.org/OFL")): name(i, text)
    labels = {ZERO: "Zero tolerance", **{t: n for n, t in STYLES.items() if t and style == "Redacted"}}
    for r in font["GSUB"].table.FeatureList.FeatureRecord:
        if r.FeatureTag in labels:
            p = r.Feature.FeatureParams = ot.FeatureParamsStylisticSet()
            p.Version, p.UINameID = 0, names.addMultilingualName({"en": labels[r.FeatureTag]}, font, mac=False)
    font["head"].fontRevision = 1.0
    font["post"].formatType = 3.0
    return font


def main():
    prose = merge(merge(one_machine(PROSE), one_machine(CODE_START), unless=True), one_machine(SURELY_PROSE))
    parts = prose, pack(RUST), pack(SHARED), pack(WORDS)
    print("states:", len(prose[1]), *[[len(m[1]) for m in group] for group in parts[1:]])
    (HERE / "dist").mkdir(exist_ok=True)
    with ProcessPoolExecutor(4) as pool:
        for line in pool.map(save, STYLES, [parts] * len(STYLES)): print(line)


def save(style, parts):
    font = build(style, *parts)
    path = HERE / "dist" / f"Stainless{'' if style == 'Redacted' else '-' + style}.ttf"
    font.save(path)
    if style == "Redacted":
        font = TTFont(path); font.flavor = "woff2"; font.save(path.with_suffix(".woff2"))
    return f"{path.name} {path.stat().st_size // 1024} KB"


if __name__ == "__main__":
    main()

"""Shape text with HarfBuzz and check that exactly the lines the regular expressions match are hidden."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

import corpus
from build import PHRASE, STYLES, ZERO
import documents
import rules

HERE = Path(__file__).parent


def show(line, mask): return "".join("█" if m else c for c, m in zip(line, mask))


class Font:
    def __init__(self, name="Stainless"):
        path = HERE / f"dist/{name}.ttf"
        tt = TTFont(path)
        self.cmap = tt.getBestCmap()
        self.plain = {tt.getGlyphID(g) for g in self.cmap.values()}
        self.font = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))

    def shape(self, line, *features):
        if not line: return []
        buf = hb.Buffer(); buf.add_str(line); buf.guess_segment_properties()
        hb.shape(self.font, buf, {f: True for f in features})
        assert all(p.x_advance == 600 for p in buf.glyph_positions), line
        assert [i.cluster for i in buf.glyph_infos] == list(range(len(line))), line
        return [i.codepoint for i in buf.glyph_infos]

    def hidden(self, line, *features):
        """One True or False per character."""
        return [g not in self.plain for g in self.shape(line, *features)]


def check(name, lines):
    font, n = Font(), 0
    for line in lines:
        if not line or any(ord(c) not in font.cmap for c in line): continue
        for zero, features in ((False, ()), (True, (ZERO,))):
            want, got = rules.hidden(line, zero), font.hidden(line, *features)
            assert got == want, f"{name} {features}: {line!r} want {show(line, want)!r} got {show(line, got)!r}"
        n += 1
    return f"{name}: font and regular expressions agree on {n} lines"


def check_corpus(name, n):
    lines = corpus.lines(name)
    if not lines: return f"{name}: skipped, no code found on this machine"
    corpus.random.Random(3).shuffle(lines)
    return check(name, lines[:n])


def check_documents(n):
    lines = documents.documents()
    documents.random.Random(3).shuffle(lines)
    return check("mixed documents", [l for _, l in lines[:n]]) if lines else "mixed documents: skipped, none on this machine"


def typing(lines):
    """Every prefix, as if someone were typing."""
    return check("typing", [line[:i] for line in lines for i in range(1, len(line) + 1)])


def styles():
    font = Font()
    rust, ruby = "    let mut x = foo(1)?;", "  scope :recent, -> { order(:id) }"
    seen = set()
    for style, tag in STYLES.items():
        features = [tag] if tag else []
        a = tuple(font.shape(rust, *features)); seen.add(a)
        assert not set(a[4:]) & (font.plain - {font.shape(" ")[0]}), style
        assert font.shape(ruby, *features) == font.shape(ruby), style
        # The separate font files must hide the same lines without any feature.
        own = Font("Stainless" + ("" if style == "Redacted" else f"-{style}"))
        assert not set(own.shape(rust)) & own.plain and set(own.shape(ruby)) <= own.plain, style
        assert not set(own.shape("}", ZERO)) & own.plain, style
    assert len(seen) == len(STYLES)
    return f"styles: all {len(seen)} differ and leave Ruby alone"


def mixed():
    """In a document, exactly the Rust goes: not the sentences around it, not the Ruby."""
    font = Font()
    text = (HERE / "samples/notes.md").read_text("utf8")
    start, end = text.index("    pub fn"), text.index("    }\n\nIt is")  # a lone brace could be any language
    code = "\n".join("█" * len(line) for line in text[start:end].split("\n"))
    want = text[:start] + code + text[end:]
    for part in ("Err(CartError::Overflow)", ".unwrap()"): want = want.replace(part, "█" * len(part))
    seen = [show(line, font.hidden(line)) for line in text.splitlines()]
    assert seen == want.splitlines(), "\n".join(seen)
    for line, want in [
        ("Call Vec::new() and then x.unwrap() twice.", "Call ██████████ and then ██████████ twice."),
        ("Use `let mut x = 5;` when it changes.", "Use `██████████████` when it changes."),
        ("for each of the carts we call `Some(x)`,", "for each of the carts we call `███████`,"),
        ("Rust is amazing, as long as nobody looks at it.", None),
        ("If let me know, or use the pub instead; the match is on.", None),
        ("- Return early if the type is a String.", None),
    ]:
        assert show(line, font.hidden(line)) == (want or line), show(line, font.hidden(line))
    return "mixed: only the Rust in notes.md is hidden"


def samples():
    font = Font()
    wrong = []
    for name in ("cart.rb", "tricky.rb", "other.txt"):
        for line in (HERE / "samples" / name).read_text("utf8").splitlines():
            line = line.replace("\t", "    ")
            if any(font.hidden(line)): wrong.append(f"{name}: {line}")
            # Even with zero tolerance, Ruby may lose nothing but lone brackets.
            if name.endswith(".rb") and line.strip(" [](){},;") and any(font.hidden(line, ZERO)): wrong.append(f"{ZERO}: {line}")
    assert not wrong, wrong
    left = [l for l in (HERE / "samples/main.rs").read_text("utf8").splitlines() if l and not all(font.hidden(l))]
    return "samples: Ruby and others stay visible. Rust still showing: " + " / ".join(l.strip() for l in left)


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    rust = [l for l in (HERE / "samples/main.rs").read_text("utf8").splitlines() if l]
    every = [l.replace("\t", "    ") for p in sorted((HERE / "samples").iterdir()) for l in p.read_text("utf8").splitlines()]
    with ProcessPoolExecutor(6) as pool:
        jobs = [pool.submit(styles), pool.submit(mixed), pool.submit(samples), pool.submit(typing, rust), pool.submit(check, "sample files", every), pool.submit(check_documents, 2 * n)]
        for name in corpus.SETS:
            jobs.append(pool.submit(check_corpus, name, n))
        bad = 0
        for job in jobs:
            try: print("ok  ", job.result())
            except AssertionError as e: bad += 1; print("FAIL", str(e)[:400])
    sys.exit(bad > 0)

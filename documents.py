"""Measure the rules on documents that mix prose and Rust: README files of crates on this machine."""
import random, re, sys
from pathlib import Path
from rules import RUST, hidden

def blocks(text):
    """Yield (kind, line): "rust" in a Rust code block, "other" in another block, else "prose"."""
    kind = None
    for line in text.splitlines():
        fence = re.match(r"\s*(```+|~~~+)\s*([\w-]*)", line)
        if fence:
            tag = fence[2].lower()
            kind = None if kind else "rust" if tag in ("rust", "rs", "no_run", "ignore") else "other"
        elif line.strip():
            yield kind or "prose", line.rstrip().replace("\t", "    ")

def documents(n=250, seed=1):
    found = [p for d in (Path.home() / ".cargo/registry/src").glob("*/*") for p in d.glob("README.md")]
    found.sort(); random.Random(seed).shuffle(found)
    out = []
    for p in found[:n]:
        try: out += list(blocks(p.read_text("utf8")))[:200]
        except (UnicodeDecodeError, OSError): pass
    return out

if __name__ == "__main__":
    lines = documents()
    old = [re.compile(r) for r in RUST]
    for kind in ("rust", "other", "prose"):
        ls = [l for k, l in lines if k == kind and len(l) < 1000]
        chars = sum(map(len, ls)) or 1
        now = [hidden(l) for l in ls]
        whole = [l for l in ls if any(r.match(l) for r in old)]
        print(f"{kind:6} {len(ls):5} lines  text hidden {sum(map(sum, now))/chars:7.2%}   (judging whole lines: {sum(map(len, whole))/chars:7.2%})")
        if "-v" in sys.argv:
            show = [(l, h) for l, h in zip(ls, now) if (not any(h) if kind == "rust" else any(h))]
            for l, h in random.Random(1).sample(show, min(28, len(show))):
                print("    ", "".join("█" if x and c != " " else c for c, x in zip(l, h))[:150])
                if kind != "rust": print("    |", l[:150])

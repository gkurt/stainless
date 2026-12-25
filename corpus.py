"""Measure the rules on code found on this machine: how much Rust is caught, how much else is."""
import os, random, re, sys
from itertools import islice
from pathlib import Path
from rules import RUST, SHARED

HOME = Path.home()
SETS = {
    "Rust": (HOME / ".cargo/registry/src", ".rs"),
    "Python": (Path(sys.base_prefix) / "Lib", ".py"),
    "C headers": (Path(sys.base_prefix) / "include", ".h"),
    "TypeScript": (Path(__file__).parent.parent, ".ts"),
    "JavaScript": (Path(__file__).parent.parent, ".js"),
}

# Everything under these folders, for languages that turn up all over the place.
LAB, CODE = Path(__file__).parent.parent, HOME / ".vscode/extensions"
for name, root, ext in (("C++", HOME / "AppData/Local/emsdk/upstream/emscripten", ".cpp"), ("CSS", LAB, ".css"),
                        ("Markdown", CODE, ".md"), ("Kotlin", LAB / "altx", ".kt")):
    SETS[name] = root, ext

def files(root, ext, n, rng):
    # Sample folders first: walking everything would take minutes.
    tops = [p for d in root.iterdir() if d.is_dir() for p in ([d] if root.name in ("include", "Lib") else d.iterdir())]
    if ext in (".ts", ".js"):
        tops = [p for d in root.iterdir() if (d / "node_modules").is_dir() for p in (d / "node_modules").iterdir()]
    if ext in (".cpp", ".css", ".md", ".kt"):
        found = []
        for folder, dirs, names in os.walk(root):
            found += [Path(folder, n) for n in names if n.endswith(ext)]
            if len(found) > 4 * n: break
        rng.shuffle(found)
        return found[:n]
    tops.append(root) if root.name in ("include", "Lib") else None
    tops.sort(); rng.shuffle(tops)
    out = []
    for t in tops:
        if t.is_dir():
            it = t.glob("*" + ext) if t == root else t.rglob("*" + ext)
            some = [p for p in islice(it, 60) if ".min." not in p.name]
            out += rng.sample(some, min(3, len(some)))  # few files from many projects
        if len(out) >= n: break
    return out[:n]

def lines(name, n=900, seed=1):
    root, ext = SETS[name]
    if not root.is_dir(): return []
    out = []
    for p in files(root, ext, n, random.Random(seed)):
        try: out += [l.rstrip().replace("\t", "    ") for l in p.read_text("utf8").splitlines()[:300]]
        except (UnicodeDecodeError, OSError): pass
    return [l for l in out if l.strip() and len(l) < 200]

if __name__ == "__main__":
    rust = [re.compile(r) for r in RUST]
    both = rust + [re.compile(r) for r in SHARED]
    rng = random.Random(2)
    for name in SETS:
        ls = lines(name)
        if not ls: print(name, "none found"); continue
        ls = rng.sample(ls, min(len(ls), 20000))
        hit = [l for l in ls if any(r.match(l) for r in rust)]
        z = sum(any(r.match(l) for r in both) for l in ls)
        print(f"{name:11} {len(ls):6} lines  hidden {len(hit)/len(ls):7.2%}  zero tolerance {z/len(ls):7.2%}")
        if "-v" in sys.argv:
            show = [l for l in ls if not any(r.match(l) for r in (both if "-z" in sys.argv else rust))] if name == "Rust" else hit
            for l in rng.sample(show, min(len(show), 25)):
                why = next((r.pattern[:40] for r in rust if r.match(l)), "")
                print("   ", l[:100], "   <<", why)

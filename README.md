# Stainless

A monospace font that spots Rust code and hides it. Made for DHH, who finds Rust
amazing as long as he doesn't have to look at it (paraphrased; he is not involved).

There is no script or plugin. The detection runs in the font's own layout rules (GSUB),
so it works as you type: `fn main` is fine, `fn main(` is gone. Ruby is left alone.

## Ways to hide it

| Font file | Or feature | Rust becomes |
| --- | --- | --- |
| `Stainless.ttf` | on by default | black bars |
| `Stainless-Blank.ttf` | `ss01` | nothing |
| `Stainless-Tofu.ttf` | `ss02` | missing-character boxes |
| `Stainless-Mosaic.ttf` | `ss03` | coarse pixels |
| `Stainless-Grawlix.ttf` | `ss04` | `#$%&!` |
| `Stainless-Ruby.ttf` | `ss05` | `# rewrite it in Ruby` |

`ss10` is zero tolerance. It also hides lines Rust shares with other languages, such as
`}` and `let x = 1;`. It works in every file, and hits a lot of JavaScript and C.
Ruby only loses lone brackets.

In CSS: `font-feature-settings: "ss05", "ss10"`. To see everything: `"ccmp" 0`.

## How it works

`rules.py` describes Rust as ordinary regular expressions. `automaton.py` compiles them to
state machines, and `build.py` writes those as GSUB lookups. For each machine the font:

1. puts an invisible marker after every character;
2. walks along the line, storing the machine's state in each marker;
3. if the line is Rust, passes that back to the first character;
4. folds the markers away, leaving normal or hidden characters of the same width.

## How well it works

Share of non-blank lines hidden, from `corpus.py` on code found on the author's machine:

| Language | Lines | Default | Zero tolerance |
| --- | --- | --- | --- |
| Rust | 20000 | 55.27% | 83.34% |
| Python | 20000 | 0.01% | 0.79% |
| C headers | 4905 | 0.06% | 37.55% |
| TypeScript | 20000 | 0.03% | 34.80% |
| JavaScript | 20000 | 0.01% | 55.37% |

A font sees one line at a time, so lines that could be any language stay visible unless
`ss10` is on. Swift's `if let` and `for x in y {`, `///` comments, and Zig's `fn` do get hidden.

## Limits

- Tested in Chromium and HarfBuzz only. The app must apply the `ccmp` feature.
- If a long line wraps, each piece is judged alone, so part of it can show.
- Bold or italic inside a line also splits it.
- This is a joke, not a security tool: the text can still be selected and copied.
- Latin letters only.

## Build and test

```
uv venv .venv
uv pip install -p .venv -r requirements.txt
.venv/Scripts/python build.py       # writes dist/ (.venv/bin/python on macOS and Linux)
.venv/Scripts/python test_font.py   # compares the font with the regular expressions
.venv/Scripts/python corpus.py -v   # hit rates, with examples of false alarms
```

`index.html` is the demo; serve the folder with `python -m http.server`.

## License

The fonts are under the [SIL Open Font License](OFL.txt). Letters are from JetBrains Mono;
`source/` holds a copy cut down to the characters used here.

# Stainless

**[Try it](https://gkurt.com/stainless/)** or [download the font](https://gkurt.com/stainless/dist/Stainless.ttf)

A monospace font for documents that mix prose and code. It hides the Rust and nothing else. Made for DHH, who finds Rust
amazing as long as he doesn't have to look at it (paraphrased; he is not involved).

There is no script or plugin. The detection runs in the font's own layout rules (GSUB),
so it works in anything you read or type. Sentences stay, Ruby stays:

![A note with sentences, Ruby and Rust. The Rust is black bars.](share.png)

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

The font first works out which lines are sentences. Then it looks for Rust in three places:

- **Lines of code**: a line that is Rust is hidden whole.
- **Between backticks**: in a sentence, only the quoted code is hidden.
- **Single words**: `Vec::new()` or `.unwrap()` in a sentence without backticks.

`rules.py` describes all of this as ordinary regular expressions. `automaton.py` compiles them to
state machines, and `build.py` writes those as GSUB lookups. For each machine the font:

1. puts an invisible marker after every character;
2. walks along the text, storing the machine's state in each marker;
3. if the text is Rust, passes that back to its first character;
4. folds the markers away, leaving normal or hidden characters of the same width.

## How well it works

In the README files of 250 crates, which mix prose and labeled Rust (`documents.py`), the font hides
66% of the text in Rust blocks and 1.3% of the prose. In samples, nearly all of that 1.3% was Rust
quoted in a sentence.

In source files (`corpus.py`), share of text hidden:

| Language | Lines | Default | Zero tolerance |
| --- | --- | --- | --- |
| Rust | 20000 | 76.50% | 89.23% |
| Python | 15400 | 0.01% | 0.16% |
| C headers | 807 | 0.00% | 25.29% |
| TypeScript | 10551 | 0.00% | 29.17% |
| JavaScript | 17765 | 0.09% | 51.89% |
| C++ | 20000 | 4.70% | 59.85% |
| CSS | 10669 | 0.00% | 66.85% |
| Markdown | 20000 | 0.07% | 5.67% |
| Kotlin | 2205 | 0.09% | 8.76% |

A font sees one line at a time, so lines that could be any language stay visible unless
`ss10` is on. Lines that look the same in Rust and a relative do get hidden: C++ paths such as
`std::string` and `struct Name {`, Swift's `if let` and `for x in y {`, `///` comments, Zig's `fn`.

Ruby is checked against two hand-written samples, `samples/cart.rb` and the deliberately awkward
`samples/tricky.rb`. Nothing in them may be hidden, apart from lone brackets with `ss10`.

## Limits

- Tested in Chromium and HarfBuzz only. The app must apply the `ccmp` feature.
- If a line wraps, each piece is judged alone. Part of a long line of Rust can show.
- Rust quoted in a sentence without backticks is found word by word, so `let mut x = 5` stays there.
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
Every push to `main` builds, tests and deploys the site.

The link preview, `share.png`, is a 1200x630 screenshot of `share.html`:

```
chrome --headless --hide-scrollbars --disable-lcd-text --allow-file-access-from-files --window-size=1200,630 --virtual-time-budget=3000 --screenshot=share.png share.html
```

## License

The fonts are under the [SIL Open Font License](OFL.txt). Letters are from JetBrains Mono;
`source/` holds a copy cut down to the characters used here.

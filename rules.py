"""What counts as a line of Rust, as plain regular expressions.

build.py compiles these into the font. Keep to literals, classes, groups, | * + ? {m,n},
^ at the very start and $ at the very end: no \\b, look-arounds or back-references.
A line is Rust when any pattern is found in it.
"""

# Something that is not part of a word, or the start of the line.
B = r"(?:^|.*[^A-Za-z0-9_])"
ID = r"[A-Za-z_][A-Za-z0-9_]*"
VIS = r"(?:pub(?:\([a-z:_ ]+\))? +)?"

RUST = [
    # Items
    rf"^ *{VIS}(?:default +)?(?:const +)?(?:async +)?(?:unsafe +)?(?:extern +(?:\"[A-Za-z-]*\" +)?)?fn +{ID} *[(<]",
    rf"^ *pub(?:\([a-z:_ ]+\))? +(?:fn|struct|enum|trait|mod|use|type|const|static|unsafe|async|extern|union|crate|{ID} *:)",
    rf"^ *{VIS}struct +{ID}(?:<.*>)? *(?:;|\(|where)",
    rf"^ *{VIS}mod +{ID} *[;{{]",
    rf"^ *{VIS}use +(?:{ID}|::{ID}|\{{)(?:::|;| +as ).*",
    r"^ *extern +crate ",
    r"^ *(?:unsafe +)?impl(?: *<|.* for .*[{,]? *$| +[A-Za-z_:]+(?:<.*>)? *\{)",
    rf"^ *(?:unsafe +)?trait +{ID}[^=]*[{{:]",
    rf"^ *{VIS}(?:static +(?:mut +)?|const +)[A-Z_][A-Z0-9_]* *: *[^=]+=",
    r"^ *unsafe *\{",
    r"^ *macro_rules! ",
    r"^ *where$",
    # Attributes and doc comments
    r"^ *#!?\[[a-z_:]+(?:\(|\]| *=)",
    r"^ *//!",
    r"^ */// ?(?:[^<\\/ @].*)?$",
    # Bindings and control flow
    rf"{B}let +mut ",
    rf"{B}(?:if|while) +let +",
    rf"^ *let +(?:\(|&|{ID}(?:::{ID})*[({{])[^=]*= .*[;{{(|]$",
    rf"^ *let +{ID} *: *(?:&|\[|[iuf](?:8|16|32|64|128|size)|bool|char|String|Vec|Option|Result|Box|Arc|Rc)(?:[^A-Za-z0-9_].*)?[;{{(\[]$",
    rf"^ *let +[a-z]+_[a-z0-9_]* *(?:=.*)?;$",
    r"^ *let .*\?;$",
    r"^ *let +.* else *\{",
    rf"^ *(?:.*= *|return +|.*\()?match +[^(].*\{{$",
    rf"^ *(?:'[a-z_]+: *)?for +[^()]+ in +.*\{{$",
    r"^ *(?:'[a-z_]+: *)?loop *\{$",
    r"^ *(?:\} *else +)?(?:if|while) +[^( ].*(?:::|\.is_[a-z]).*\{$",
    # Match arms
    rf"^ *(?:\| *)?&?(?:{ID}::)+{ID}(?: *[({{].*[)}}]| *\| *{ID}.*| if .*) *=>",
    r"^ *(?:Some|Ok|Err)\(.*\) *(?:if .*)?=>",
    r"^ *(?:None|_)(?: if .*)? *=>",
    # Types and expressions that only Rust spells this way
    rf"{B}&(?:mut|'[a-z_]+|dyn|self|str)[^A-Za-z0-9_]",
    rf"{B}&(?:mut|self|str)$",
    rf"{B}(?:dyn|impl) +[A-Z]",
    rf"{B}(?:Option|Result|Vec|Box|Arc|Rc|RefCell|HashMap|Cow|PhantomData|NonNull)(?:::)?<",
    rf"{B}(?:Vec|Box|Arc|Rc|String|HashMap|Cell|RefCell|Mutex|Ordering|Self|self|crate|super|std|core|alloc)::",
    r".*[A-Za-z0-9_]::<",
    r".*<'[a-z_]+[,>:]",
    r".*'static",
    rf"{B}async +move[^A-Za-z0-9_]",
    rf"{B}(?:println|print|eprintln|eprint|format|panic|assert|assert_eq|assert_ne|debug_assert|vec|write|writeln|todo|unimplemented|unreachable|matches|dbg|cfg|concat|stringify|include_str|env|quote|info|debug|trace|warn|error)! *[(\[{{]",
    rf"^ *(?:{ID}::)*{ID}! *(?:[(\[] *$|\{{|\(.*\) *;$)",
    r"^ *(?:return +)?(?:Ok|Err|Some)\(.*\)[,;]?$",
    r"^ *(?:Ok|Err|Some)\($",
    r".*\.(?:unwrap|expect|iter|iter_mut|into_iter|as_ref|as_mut|as_str|as_ptr|to_owned|to_vec|to_string|unwrap_or|unwrap_or_else|unwrap_or_default|ok_or|ok_or_else|map_err|and_then|is_some|is_none|is_ok|is_err|into|try_into|borrow_mut|cloned|copied|collect|chars|is_empty|len)(?:\(\)|\(\||::)",
    r".*\)\?(?:;|,|\)*[;,]?$)",
    rf"{B}as +(?:[iu](?:8|16|32|64|128|size)|f32|f64|\*const|\*mut|_)(?:[^A-Za-z0-9_]|$)",
    rf"{B}[0-9][0-9_]*(?:[iu](?:8|16|32|64|128|size)|f32|f64)(?:[^A-Za-z0-9_]|$)",
    rf"^ *{ID}: +(?:&|[iuf](?:8|16|32|64|128|size),?$|bool,$|String,$|Self|\*const|\*mut)",
    rf".*[(,=] *(?:move +)?\|(?:{ID}|_|&{ID}|\([a-z_, ]+\))\| *(?:\{{|[a-z&*!(]).*",
    r"^ *\) *-> *[^{:]+(?:\{|;|where|$)",
    r"^ *(?:&?\*?(?:mut +)?)?self\.[a-z_0-9.]+ *(?:[-+*/|&^]?= .*|\(.*\)|\..*);$",
]

# Lines Rust shares with its neighbours, but not with Ruby, apart from lone brackets. Only the "zero tolerance" feature hides these.
SHARED = [
    r"^ *[\])}]+[;,]?$",
    r"^ *let .*",
    r"^ *\} *else *\{$",
    r"^ *// .*",
    r"^ *//$",
    r"^ *return.*;$",
    r"^ *[A-Za-z_*&(].*;$",
    r"^ *(?:\} *else +)?(?:if|while|match|for) .*\{$",
    rf"^ *{ID}(?:::{ID})* *\{{$",
    rf"^ *{ID}(?:::{ID})+(?:\(.*[,;)({{])?,?$",
    r"^ *[a-z_.]+\(.*[{(]$",
    r"^ *\.[a-z_0-9]+(?:\(.*|\?.*|;|,)?$",
]

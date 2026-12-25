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
    rf"^ *{VIS}use +(?:::)?[a-z_][a-z0-9_]*::.*",
    rf"^ *{VIS}use +[A-Za-z_:{{].*[;{{]$",
    r"^ *extern +crate ",
    r"^ *(?:unsafe +)?impl(?: *<|.* for .*[{,]? *$| +[A-Za-z_:]+(?:<.*>)? *\{)",
    rf"^ *(?:unsafe +)?trait +{ID}[^=]*[{{:]",
    rf"^ *{VIS}(?:static +(?:mut +)?|const +)[A-Z_][A-Z0-9_]* *: *[^=]+=",
    r"^ *unsafe *\{",
    r"^ *macro_rules! ",
    r"^ *where$",
    # Attributes and doc comments
    r"^ *#!?\[[a-z_:]+(?:\(|\]$|\] *(?://|pub|fn|struct|enum|mod|extern|use|impl|static|const|#)| *=)",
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
    rf"^ *(?:.*= *|return +|.*\()?match +[^(=].*\{{$",
    rf"^ *(?:'[a-z_]+: *)?for +[^()]+ in +.*\{{$",
    r"^ *(?:'[a-z_]+: *)loop *\{$",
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
    r".*'static(?:[ ,>;)+{\[(`]|$)",
    rf"{B}async +move[^A-Za-z0-9_]",
    rf"{B}(?:println|print|eprintln|eprint|format|panic|assert|assert_eq|assert_ne|debug_assert|vec|write|writeln|todo|unimplemented|unreachable|matches|dbg|cfg|concat|stringify|include_str|env|quote|info|debug|trace|warn|error)! *[(\[{{]",
    rf"^ *(?:{ID}::)*{ID}! *(?:[(\[] *$|\{{|\(.*\) *;$)",
    r"^ *(?:return +)?(?:Ok|Err|Some)\(.*\)[,;]?$",
    r"^ *(?:Ok|Err|Some)\($",
    r".*\.(?:unwrap|expect|iter|iter_mut|into_iter|as_ref|as_mut|as_str|as_ptr|to_owned|to_vec|to_string|unwrap_or|unwrap_or_else|unwrap_or_default|ok_or|ok_or_else|map_err|and_then|is_some|is_none|is_ok|is_err|into|try_into|borrow_mut|cloned|copied|collect|chars|is_empty|len)(?:\(\)|\(\||::)",
    r"^ *[^#/ ].*[A-Za-z0-9_>]\(.*\)\?\)*[;,]?$",
    r"^ *[})]*\)\?[;,]$",
    rf"{B}as +(?:[iu](?:8|16|32|64|128|size)|f32|f64|\*const|\*mut|_)(?:[^A-Za-z0-9_]|$)",
    rf"{B}[0-9][0-9_]*(?:[iu](?:8|16|32|64|128|size)|f32|f64)(?:[^A-Za-z0-9_]|$)",
    rf"^ *{ID}: +(?:&|[iuf](?:8|16|32|64|128|size),?$|bool,$|String,$|Self|\*const|\*mut)",
    rf".*[(,=] *(?:move +)?\|(?:{ID}|_|&{ID}|\([a-z_, ]+\))\| *(?:\{{|[a-z&*!(]).*",
    r"^ *\) *-> *[^{:]+(?:\{|;|where|$)",
    r"^ *(?:&?\*?(?:mut +)?)?self\.[a-z_0-9.]+ *(?:[-+*/|&^]?= .*|\(.*\)|\..*);$",
    # Smaller tells, found by looking at what still got through
    r"^ *type +[A-Z][A-Za-z0-9]*(?:: .*)?;$",
    r"^ *type +(?:Output|Error|Item|Target|Err|Future|IntoIter|Owned) *= *[^{|]*;$",
    r"^ *type +[A-Za-z0-9<>', ]+ *= .*::.*;$",
    r".*\$[a-z_]+ *: *(?:ident|expr|ty|tt|pat|path|block|stmt|literal|lifetime|vis|meta|item)[^A-Za-z0-9_]",
    r".*\$\( *\$|.*\$\(#\[|.*\$crate",
    r"^ *(?:pub +)?(?:unsafe +)?fn +(?:\$|[A-Za-z_][A-Za-z0-9_]* *->)",
    r"(?:^|.*[^A-Za-z0-9_])[a-z_][a-z0-9_]*::[A-Z<{*]",
    r"(?:^|.*[^A-Za-z0-9_])[a-z_][a-z0-9_]*::[a-z0-9_]+(?:::|;|\)|!|<|\?|\(.*\)[;,?.)]$)",
    r"(?:^|.*[^A-Za-z0-9_])[a-z_][a-z0-9_]*::[a-z0-9]*_[a-z0-9_]*",
    r"(?:^|.*[^A-Za-z0-9_])[A-Z][A-Za-z0-9]*::(?:new|default|from|empty|builder|(?:with|from|try|new)_[a-z0-9_]+)\(",
    r"^ *[a-z_][a-z0-9_]*: None,?$",
    r"^ *(?:Self|[A-Z][a-z0-9]?): +\??[A-Z][A-Za-z0-9:]*(?:<.*>|\(.*\))?(?: *\+ .*|,)$",
    r".*[+:] +\??(?:Sized|Send|Sync|Copy|Clone|Debug|Default|Eq|Ord|Hash|PartialEq|PartialOrd|Unpin)(?: *[,>+{]|$)",
    r".*[A-Za-z0-9_>)]>::[A-Za-z_]",
    r".*\.await(?:[?;,.)]|$)",
    r".*\.(?:finish|as_slice|as_deref|as_mut_ptr|as_mut_slice|to_le_bytes|to_be_bytes|unwrap_unchecked|to_ascii_lowercase|into_inner|into_boxed_slice|try_clone|lock|borrow)\(\)",
    r".*\.(?:unwrap_or|unwrap_or_else|unwrap_or_default|map_err|ok_or|ok_or_else|map_or|map_or_else|is_some_and|extend_from_slice|push_str|with_capacity|get_mut|(?:wrapping|checked|saturating|overflowing)_[a-z]+)\(",
    r"^ *let +.*[a-z0-9]_[a-z0-9].*;$",
    r"^ *let .*self[.;,)].*",
    r"^ *let .*= *[&*][a-z_(\[]",
    r"^ *(?:let +)?.*= *(?:if .*|loop *|unsafe *)\{",
    r"^ *(?:\} *else +)?(?:if|while) +[^( ].*[a-z0-9]_[a-z0-9].* \{$",
    r"^ *(?:\} *else +)?(?:if|while) +!?self\..* \{$",
    r".*[A-Za-z0-9')]\.\.=",
    r"(?:^|.*[^A-Za-z0-9_])(?:ref +)?mut +[a-z_][a-z0-9_]* *[:,)=]|(?:^|.*[^A-Za-z0-9_])ref +[a-z_]+\)",
    r"(?:.*[:<(\[&,] *|^ *)(?:[iu](?:8|16|32|64|128|size)|f32|f64)(?:[,>;)\]]|$)",
    r"(?:^|.*[^A-Za-z0-9_])(?:Ok|Err|Some)\([^)]",
    r"^ *\| +&?(?:[A-Za-z_][A-Za-z0-9_]*::)+[A-Za-z_][A-Za-z0-9_]*",
    r"(?:^|.*[^A-Za-z0-9_])Self *[{(]",
    r".*\[[^\[\];]+; *[A-Za-z0-9_:]+\]",
    r".*[(,] *(?:move +)?\|\|",
    rf"{B}move +\|",
    r"^ *where +(?:[A-Z]|&|<)[^=;]*: ",
    r"^ *// (?:SAFETY|Safety):",
    r"^ *struct +[A-Z][A-Za-z0-9]*(?:<.*>)? *\{",
    r".*b'(?:\\.|.)' *(?:=>|\||\.\.)",
    r"^ *\*[a-z_.]+ *[-+*/|&^%]= .*;$",
    r".*\.[a-z0-9]+_[a-z0-9_]+\(.*;$",
    r"^ *(?:self\.)?[a-z0-9]+_[a-z0-9_.]*\.[a-z0-9_]+\(.*;$",
    r".*=> *(?:::)?[a-z_]+::",
    r".*target_(?:os|feature|arch|vendor|env|endian|family|pointer_width|has_atomic) *= *\"",
    r"^ *type +[A-Za-z0-9_]+ *: .*;$",
    r"^ *type +[A-Za-z0-9_]+ *= *(?:[iu](?:8|16|32|64|128|size)|f32|f64);$",
    r".*[{,] *\.\. *[})]",
    r".*[(,=] *&\[",
    r".*\((?:move +)?\|[a-z_&(][^|]*\|",
]

# Lines Rust shares with its neighbours, but not with Ruby, apart from lone brackets. Only the "zero tolerance" feature hides these.
SHARED = [
    r"^ *[\])}]+[;,]?$",
    r"^ *let +[^: ].*",
    r"^ *\} *else *\{$",
    r"^ *// .*",
    r"^ *//$",
    r"^ *return.*;$",
    r"^ *[A-Za-z_*&(].*;$",
    r"^ *(?:\} *else +)?(?:if|while|match|for) .*[^(]\{$",
    r"^ *(?:[A-Za-z0-9_]+::)*[A-Z][A-Za-z0-9_]* *\{$",
    rf"^ *{ID}(?:::{ID})+\(.*[,;({{]$",
    r"^ *\.[a-z_0-9]+(?:\(.*|\?.*|;|,)?$",
]

# In documents, code sits between sentences. A line that starts like a sentence is never hidden
# whole: only the code inside it is.
LEAD = r"^ *(?:[-*+>#]+ +|[0-9]+[.)] +)*[\"(*_\[]*"
PROSE = [
    LEAD + r"(?:[A-Za-z][A-Za-z'-]+|[aAI])[*_)\"]* +[A-Za-z`\"'\[]",
    LEAD + r"[A-Z][a-z']*[,.;]? +[A-Za-z0-9`\"'\[&#]",
    LEAD + r"[A-Z][a-z]+: +[A-Za-z]+ +[A-Za-z`]",
]
# These settle it, even for a wrapped sentence that happens to start with "for" or "use".
SURELY_PROSE = [
    r"^ *[a-z]+(?: +[a-z]+){4}[ ,.]",
    r"^[^\"/]*`",
]
# Otherwise, a line starting with one of these is code. (Must match before PROSE does.)
CODE_START = [
    r"^ *(?:pub|let|use|fn|impl|struct|enum|trait|mod|const|static|unsafe|async|extern|where|match|if|while|for|loop|return|type|else|move|ref|mut|dyn|in|as|break|crate|default|union) ",
]

# Single words that are Rust on their own, for sentences that mention code without backticks.
W = r"^[(\"\[]*"
WORDS = [
    W + r"&(?:mut|dyn|self|str)[)\",.;:]*$",
    W + r"&?(?:Option|Result|Vec|Box|Arc|Rc|RefCell|PhantomData|NonNull)(?:::)?<",
    W + r"(?:Vec|Box|Arc|Rc|String|HashMap|RefCell|Mutex|Self|crate|super|std|core|alloc)::[A-Za-z<{*]",
    W + r"[a-z_][a-z0-9_]*::(?:[A-Z<{*]|[a-z0-9]*_|[a-z0-9]+\(\))",
    W + r"[A-Z][A-Za-z0-9]*::(?:new|default|from|(?:with|from|try|new)_[a-z0-9_]+)\(",
    r".*[A-Za-z0-9_)]\.(?:unwrap|into_iter|iter_mut|as_ref|as_mut|unwrap_or_default)\(\)",
    r"^\.(?:unwrap|expect|into_iter|iter_mut|as_ref|as_mut|collect|map_err)\(\)",
    W + r"(?:println|eprintln|eprint|vec|dbg|macro_rules|assert_eq|assert_ne|unimplemented)!",
    W + r"(?:panic|todo|format|assert|write|writeln|matches)!\(",
    W + r"#!?\[(?:derive|cfg|test|inline|allow|deny|must_use|no_std|no_main|repr|tokio|serde)",
    W + r"(?:Ok|Err|Some)\([^)]",
    W + r"Ok\(\(\)\)",
    r".*[A-Za-z0-9_]::<",
    r".*<'[a-z_]+[,>]",
]


def hidden(line, zero=False):
    """The reference for what the font does: one True or False per character."""
    import re
    def match(patterns, text): return any(re.match(p, text) for p in patterns)
    def prose(text): return match(SURELY_PROSE, text) or match(PROSE, text) and not match(CODE_START, text)
    def spans(pattern): return [m.span() for m in re.finditer(pattern, line)]
    out = [False] * len(line)
    def hide(a, b): out[a:b] = [True] * (b - a)
    if not prose(line):
        if match(RUST, line) or zero and match(SHARED, line): hide(0, len(line))
    else:
        for a, b in spans("[^`]+"):
            if not prose(line[a:b]) and match(RUST, line[a:b]): hide(a, b)
    if not all(out):
        shown = "".join(" " if h else c for c, h in zip(line, out))
        for m in re.finditer("[^ `]+", shown):
            if match(WORDS, m[0]): hide(*m.span())
    return out

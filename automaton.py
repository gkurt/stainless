"""Compile the subset of regular expressions used in rules.py to one small state machine."""
import re._constants as C
import re._parser as parser

# Every character the font knows: printable ASCII, and one stand-in for everything else.
OTHER = "\u00e9"
ALPHABET = [chr(c) for c in range(32, 127)] + [OTHER]
ACCEPT = 0  # state 0: a match, whatever follows


class NFA:
    def __init__(self):
        self.eps, self.moves = [], []
        self.final, self.at_end = self.node(), self.node()

    def node(self):
        self.eps.append(set()); self.moves.append([])
        return len(self.eps) - 1

    def add(self, items, start):
        for op, arg in items:
            if op is C.AT:
                if arg is C.AT_END: self.eps[start].add(self.at_end); return None
                if arg is not C.AT_BEGINNING: raise ValueError(f"unsupported: {arg}")
            elif op is C.SUBPATTERN:
                start = self.add(arg[3], start)
            elif op is C.BRANCH:
                end = self.node()
                for option in arg[1]:
                    last = self.add(option, start)
                    if last is not None: self.eps[last].add(end)
                start = end
            elif op is C.MAX_REPEAT:
                low, high, body = arg
                for _ in range(low): start = self.add(body, start)
                if high is C.MAXREPEAT:
                    loop = self.node(); self.eps[start].add(loop)
                    self.eps[self.add(body, loop)].add(loop)
                    start = loop
                else:
                    end = self.node(); self.eps[start].add(end)
                    for _ in range(high - low):
                        start = self.add(body, start); self.eps[start].add(end)
                    start = end
            else:
                new = self.node()
                self.moves[start].append((charset(op, arg), new))
                start = new
        return start

    def close(self, nodes):
        seen, todo = set(nodes), list(nodes)
        while todo:
            for n in self.eps[todo.pop()]:
                if n not in seen: seen.add(n); todo.append(n)
        return frozenset(seen)


def charset(op, arg):
    if op is C.LITERAL: return frozenset(chr(arg))
    if op is C.NOT_LITERAL: return frozenset(ALPHABET) - {chr(arg)}
    if op is C.ANY: return frozenset(ALPHABET)
    if op is C.IN:
        out, negate = set(), False
        for kind, value in arg:
            if kind is C.NEGATE: negate = True
            elif kind is C.LITERAL: out.add(chr(value))
            elif kind is C.RANGE: out |= {chr(c) for c in range(value[0], value[1] + 1)}
            else: raise ValueError(f"unsupported: {kind}")
        return frozenset(ALPHABET) - out if negate else frozenset(out)
    raise ValueError(f"unsupported: {op}")


class TooBig(Exception):
    pass


def compile_rules(patterns, limit=3000):
    """Return (classes, table, ends, start): table[state][class] is the next state,
    and a line is a match if it reaches ACCEPT or stops in a state in `ends`."""
    nfa = NFA()
    root = nfa.node()
    for p in patterns:
        first = nfa.node(); nfa.eps[root].add(first)
        last = nfa.add(parser.parse(p), first)
        if last is not None: nfa.eps[last].add(nfa.final)

    # Characters no rule tells apart share a class.
    sets = list({s for m in nfa.moves for s, _ in m})
    groups = {}
    for ch in ALPHABET: groups.setdefault(tuple(ch in s for s in sets), []).append(ch)
    classes = list(groups.values())

    index, table, ends, order = {"accept": 0}, [[0] * len(classes)], {0}, []
    def number(nodes):
        key = "accept" if nfa.final in nodes else nodes
        if key not in index:
            index[key] = len(index); order.append(key)
            if len(index) > limit: raise TooBig(limit)
        return index[key]
    start = number(nfa.close({root}))
    for nodes in order:
        if nfa.at_end in nodes: ends.add(index[nodes])
        moves = [m for n in nodes for m in nfa.moves[n]]
        table.append([number(nfa.close({to for s, to in moves if cls[0] in s})) for cls in classes])

    return shrink(classes, table, ends, start)


def shrink(classes, table, ends, start):
    """Merge states that behave the same. ACCEPT keeps number 0."""
    block = [0 if s == ACCEPT else 1 + (s in ends) for s in range(len(table))]
    size = len(set(block))
    while True:
        ids = {}
        block = [ids.setdefault((block[s], *[block[t] for t in table[s]]), len(ids)) for s in range(len(table))]
        if len(ids) == size: break
        size = len(ids)
    small = [None] * size
    for s, b in enumerate(block): small[b] = [block[t] for t in table[s]]
    # Classes that always lead to the same place are one class.
    columns = {}
    for cls, column in zip(classes, zip(*small)): columns.setdefault(column, []).extend(cls)
    return list(columns.values()), [list(row) for row in zip(*columns)], {block[s] for s in ends}, block[start]


def merge(a, b, limit=3000, unless=False):
    """One machine that matches what either of two machines matches.
    With `unless`: what a matches, except where b matched earlier in the line."""
    (classes_a, table_a, ends_a, start_a), (classes_b, table_b, ends_b, start_b) = a, b
    of_b = {ch: k for k, cls in enumerate(classes_b) for ch in cls}
    groups = {}
    for i, cls in enumerate(classes_a):
        for ch in cls: groups.setdefault((i, of_b[ch]), []).append(ch)
    index, todo, table = {None: ACCEPT, (start_a, start_b): 1}, [(start_a, start_b)], [[ACCEPT] * len(groups)]
    ends = {ACCEPT}
    for pair in todo:
        if pair == "never":
            table.append([index[pair]] * len(groups))
            continue
        x, y = pair
        if x in ends_a or y in ends_b: ends.add(index[x, y])
        row = []
        for i, j in groups:
            pair = table_a[x][i], table_b[y][j]
            if unless and pair[1] == ACCEPT and pair[0] != ACCEPT: pair = "never"
            elif ACCEPT in pair: pair = None
            if pair not in index:
                index[pair] = len(index); todo.append(pair)
                if len(index) > limit: raise TooBig(limit)
            row.append(index[pair])
        table.append(row)
    return shrink(list(groups.values()), table, ends, 1)


def one_machine(patterns):
    machine, *rest = [compile_rules([p]) for p in patterns]
    for m in rest: machine = merge(machine, m)
    return machine


def pack(patterns, limit=160):
    """Combine the patterns into a few machines. One machine for all of them would need a state
    for every combination of half-finished matches."""
    machines = []
    for one in (compile_rules([p]) for p in patterns):
        best = None
        for i, m in enumerate(machines):
            try: grown = merge(m, one, limit)
            except TooBig: continue
            cost = len(grown[1]) - len(m[1])
            if best is None or cost < best[0]: best = cost, i, grown
        if best: machines[best[1]] = best[2]
        else: machines.append(one)
    return machines

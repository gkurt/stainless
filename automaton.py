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

    # Merge states that behave the same.
    block = [0 if s == 0 else 1 + (s in ends) for s in range(len(table))]
    while True:
        ids = {}
        new = [ids.setdefault((block[s], *(block[t] for t in table[s])), len(ids)) for s in range(len(table))]
        if len(ids) == len(set(block)): break
        block = new
    small = [None] * (max(block) + 1)
    for s, b in enumerate(block): small[b] = [block[t] for t in table[s]]
    return classes, small, {block[s] for s in ends}, block[start]


def pack(patterns, limit=450):
    """Split the patterns over a few machines. One machine for all of them would need a state
    for every combination of half-finished matches."""
    groups = []
    for p in patterns:
        best = None
        for g in groups:
            try: grown = compile_rules(g[0] + [p], limit)
            except TooBig: continue
            cost = len(grown[1]) - len(g[1][1])
            if best is None or cost < best[0]: best = cost, g, grown
        if best: best[1][0].append(p); best[1][1] = best[2]
        else: groups.append([[p], compile_rules([p], limit)])
    return [machine for _, machine in groups]

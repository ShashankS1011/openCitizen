#!/usr/bin/env python3
"""What the game quietly did without: missing, outdated or replaced pieces that its log names but no test stops at.

    quiet_faults.py <log> [<log> ...]        ("-" reads a log from standard input)

Numbers are folded together, so a hundred trees of one kind make one line. The exit code is 3 if a warning was found,
so that a script can stop at it; plain notices are listed only. A line that is meant to be there goes into ACCEPTED,
with the reason."""
import collections, re, sys

SIGN = re.compile(r'\b(missing(?! ?= ?0\b)|not complete|incomplete|out of date|\(old\)|retaining|keeping the (original|old|former)|refused|falling back|in its place'
                  r'|not found|mismatch|does not match|unfitted|stale|cannot be read|changed (shore|parcel|rail|survey))', re.I)
# The engine's own words for a surface that shows its grey chequered default instead of ours: any category counts.
ENGINE = re.compile(r'Default Material will be used', re.I)
HEAD = re.compile(r'^\[[^\]]*\]\[[^\]]*\]\s*')
# a pattern, and why it is no fault
ACCEPTED = [
    (r'missing=\s*0\b', 'a count of nothing'),
]
LIMIT = 40


def read(lines):
    """(warning?, folded text) -> [times, first line as it stood]"""
    found = collections.OrderedDict()
    for line in lines:
        text = HEAD.sub('', line.strip())
        engine = ENGINE.search(text)
        if 'Log' not in text[:4] or not (engine or SIGN.search(text)) or any(re.search(p, text) for p, _ in ACCEPTED):
            continue
        category = text.split(':', 1)[0]
        if not engine and not re.match(r'Log(Temp|SpaceGame|Space\w*|Planet\w*)$', category):
            continue
        loud = bool(re.match(r'\w+: (Warning|Error):', text))
        key = (loud, re.sub(r'\d+(\.\d+)?', '#', text))
        found.setdefault(key, [0, text])[0] += 1
    return found


def main(paths):
    total = collections.OrderedDict()
    for path in paths:
        source = sys.stdin if path == '-' else open(path, errors='replace')
        for key, (n, text) in read(source).items():
            total.setdefault(key, [0, text])[0] += n
    ranked = sorted(total.items(), key=lambda kv: (not kv[0][0], -kv[1][0]))
    loud = sum(1 for (warn, _), _ in ranked if warn)
    if not ranked:
        print('quiet faults: none')
        return 0
    print(f'quiet faults: {loud} kinds of warning, {len(ranked) - loud} notices')
    for (warn, _), (n, text) in ranked[:LIMIT]:
        print(f'  {"!" if warn else " "} {n:4d}x {text[:230]}')
    if len(ranked) > LIMIT:
        print(f'  ... and {len(ranked) - LIMIT} more kinds')
    return 3 if loud else 0


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1:]))

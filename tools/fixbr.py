#!/usr/bin/env python3
"""Turns out-of-range branches reported by ca65 into an inverted branch over
a JMP (a helper for development; run it on the build's error output)."""
import re, sys
INV = {"bcc": "bcs", "bcs": "bcc", "beq": "bne", "bne": "beq", "bmi": "bpl", "bpl": "bmi", "bvc": "bvs", "bvs": "bvc"}
errs = {}
for line in sys.stdin:
    m = re.search(r"(\S+\.s)\((\d+)\): Error: Range error", line)
    if m:
        errs.setdefault(m.group(1), set()).add(int(m.group(2)))
n = 0
for path, lines in errs.items():
    src = open(path).read().split("\n")
    for ln in sorted(lines, reverse=True):
        s = src[ln - 1]
        m = re.match(r"^(\s*)(b\w\w|bra)\s+(\S+)(.*)$", s)
        if not m:
            print("skip", path, ln, s)
            continue
        ind, op, tgt, rest = m.groups()
        n += 1
        lab = "@far%d_%d" % (ln, n)
        if op == "bra":
            src[ln - 1] = "%sjmp %s%s" % (ind, tgt, rest)
        else:
            src[ln - 1:ln] = ["%s%s %s" % (ind, INV[op], lab), "%sjmp %s%s" % (ind, tgt, rest), lab + ":"]
    open(path, "w").write("\n".join(src))
print("fixed", n)

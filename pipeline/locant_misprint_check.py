#!/usr/bin/env python3
"""locant_misprint_check.py — does a patent print one of our names with other locants elsewhere? (read-only, run on Hetzner)

US5114915A prints '3,4a,8,8a-tetramethyl' once and '3,4a,8,8-tetramethyl' in its example: a misprint a parser cannot see. This
lists each name with two or more numbers that its patent prints at most twice, when the same words with up to two different
locants occur at least as often. A hit is a reason to read the patent, not a verdict: most are different compounds or OCR damage.
Run: python3 locant_misprint_check.py evidence.tsv RAW_DIR
"""
import collections
import csv
import pathlib
import re
import sys


def locants(s):
    s = re.sub(r"(?<=[\d,\s(\[-])[lI](?=[\d,\s-])", "1", s)
    return tuple(re.findall(r"\d+[a-f]?(?![a-z])", re.sub(r"[\s'′]", "", s)))


spans = collections.defaultdict(set)
for e in csv.DictReader(open(sys.argv[1], encoding="utf-8"), delimiter="\t"):
    if e["source_type"].startswith("patent"):
        spans[e["molecule_span"]].add(e["source_id"])
raw, text, hits, tried, missing = pathlib.Path(sys.argv[2]), {}, 0, 0, set()
for name, patents in sorted(spans.items()):
    words = re.findall(r"[A-Za-z]{4,}", name)
    if not words or len(name) < 12 or not re.search(r"\d.*\d", name):
        continue
    tried += 1
    rx = re.compile(r"(?<![A-Za-z])[\d(\[][\d,'a-fHlO()\[\]\s-]{0,30}?" + r"[\d,'a-fHlO()\[\]\s.-]{0,24}".join(map(re.escape, words)), re.I)
    for p in sorted(patents):
        f = raw / f"{p}.txt"
        if not f.exists():
            missing.add(p)
            continue
        t = text.setdefault(p, f.read_text(errors="replace"))
        c, sample, me = collections.Counter(), {}, locants(name)
        for m in rx.finditer(t):
            x = locants(m.group(0)); c[x] += 1; sample.setdefault(x, " ".join(m.group(0).split())[:100])
        other = [(k, sample[x]) for x, k in c.items() if x != me and len(x) == len(me)
                 and sum(a != b for a, b in zip(x, me)) <= 2 and k >= max(1, c[me])]
        if other and c[me] <= 2:
            hits += 1
            print(p, "|", name[:110], "| printed", c[me], "|", other[:3])
print(f"{tried} names searched, {hits} to read, {len(missing)} patent files missing")

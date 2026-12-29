#!/usr/bin/env python3
"""bar_stability.py — how far the terms at the 30-molecule bar depend on one source or on uncertain structures.

    python3 pipeline/bar_stability.py [release/v1.0.1]

Reads the release tables only and changes nothing. Four tests, each counting the terms that still have 30 molecules:
  1. without the assertions cited to any one patent document (each document in turn);
  2. without one of the four government databases (each in turn);
  3. without the molecules whose structure is hand-derived;
  4. with a random 3.2 % of the assertions removed (the clear-error rate the full re-read found), 2,000 draws, fixed seed."""
import collections, csv, pathlib, random, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
REL = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "release" / "v1.0.1"
BAR, RATE, DRAWS, SEED = 30, 141 / 4345, 2000, 20261229


def rd(name):
    with (REL / name).open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


E, M, T = rd("evidence.tsv"), rd("molecules.tsv"), rd("tags.tsv")
strength = {m["molecule_id"]: m["structure_strength"] for m in M}


def count(rows):
    s = collections.defaultdict(set)
    for e in rows:
        s[e["tag"]].add(e["molecule_id"])
    return {r["tag"]: len(s[r["tag"]]) for r in T}


full = count(E)
at_bar = [t for t, n in full.items() if n >= BAR]
assert sorted(at_bar) == sorted(r["tag"] for r in T if r["at_bar_30"] == "yes")


def lost(rows):
    c = count(rows)
    return {t: c[t] for t in at_bar if c[t] < BAR}


print(f"{len(at_bar)} terms at the bar; fewest molecules:", sorted((full[t], t) for t in at_bar)[:3])
docs = sorted({e["source_id"] for e in E if e["source_type"].startswith("patent")})
hits = {d: l for d in docs if (l := lost([e for e in E if not (e["source_type"].startswith("patent") and e["source_id"] == d)]))}
print(f"1. one patent document left out ({len(docs)} in turn): terms lost ->", hits or "none")
for db in ("hsdb", "cameo", "osha", "niosh"):
    print(f"2. without {db}:", lost([e for e in E if e["source_type"] != db]) or "none lost")
print("3. without hand-derived structures:", lost([e for e in E if strength[e["molecule_id"]] != "hand-derived"]) or "none lost")
rng, res, who = random.Random(SEED), collections.Counter(), collections.Counter()
k = round(RATE * len(E))
for _ in range(DRAWS):
    out = set(rng.sample(range(len(E)), k))
    l = lost([e for i, e in enumerate(E) if i not in out])
    res[len(at_bar) - len(l)] += 1
    who.update(l.keys())
print(f"4. {k} random assertions removed, {DRAWS} draws: terms at the bar ->", dict(sorted(res.items())), "lost:", dict(who))

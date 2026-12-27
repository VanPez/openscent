#!/usr/bin/env python3
"""apply_row_review.py — the row review of 2026-12-27, applied (Ivan: "Apply everything").

    python3 pipeline/apply_row_review.py            # dry run
    python3 pipeline/apply_row_review.py --write

Reads reports/openscent-v1-row-review.tsv (the list Ivan decided on) and RETIRES rows. Nothing is deleted and
review.jsonl is not touched:

  patent rows     -> lines in corpus/rows/exclusions.jsonl. A quote of a reference book retires the whole sentence
                     (the 2026-09-26 form); everything else retires single descriptors of one molecule
                     (`molecule` + `descriptors`; status.py: retired_descriptors)
  database rows   -> `excluded: true` with category, reason and date, in the row itself (as triage_pubchem.py does)

The structure repairs are lines in corpus/structures/rewrites.json, not here; only the names whose structure could
NOT be shown are retired here (HOLD). Rows are matched by the release's evidence_id, recomputed from the stored
row; every listed id must match or nothing is written.
"""
from __future__ import annotations
import collections, csv, hashlib, importlib.util, json, pathlib, re, shutil, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LIST = ROOT / "reports" / "openscent-v1-row-review.tsv"
DAY, WHO = "2026-12-27", "Ivan 2026-12-27"
_s = importlib.util.spec_from_file_location("status", ROOT / "pipeline" / "status.py")
st = importlib.util.module_from_spec(_s); _s.loader.exec_module(st)

BOOKS = {"US20100132249A1": "Arctander, Perfume and Flavor Chemicals (1969)",
         "US20080064625A1": "Bauer, Garbe, Surburg, Common Fragrance and Flavor Materials, 4th ed. (Wiley-VCH, 2001)"}
# section 2 of the list: the structure could not be shown, so the rows are held out
HOLD = {
    "Pyranol": "US11091723B2 defines the trade name by an isomer ratio: a mixture of stereoisomers, so no row",
    "Methylcyclohexanol": "the PubChem record joined to this name (CID 87468080) is an open-chain alkynal; the source does not say which methylcyclohexanol",
    "Trichloro(dichlorophenyl)silanes": "the PubChem record (CID 156614055) is phenyltrichlorosilane with two HCl; the source does not give the chlorine positions",
    "acetyl-1,1,3,4,4-pentamethyl-1,2, 3,4-tetrahydronaphthalene": "US2915561A: 'The acetyl group can occupy either the 6 or 7 positions'",
    "acetyl, hexamethyl-1,2,3,4 tetrahydronaphthalene": "US2997503A gives no positions in the quote and claims the product as a mixture of two isomers",
    "1-acetyl-3,3-dimethyl-(2-propenyl)cyclohexane": "US4021488A never states in words where the propenyl group sits (drawing only); OPSIN had chosen a position",
}
QUESTIONS = {
    1: "the adjective describes the material compared with (fresh onion, dry leaves), not the smell",
    2: "a flavour or bare 'character' statement, not a smell",
    3: "violet leaf smells green; the tag violet is the flower",
    4: "the record does not say which isomer; PubChem had picked one",
    5: "'aromatic amine-like' names a chemical class, not a smell",
    6: "'neutral' says there is no particular smell",
    7: "a menu of possible notes, not what this compound smells of",
    8: "two isomers described together",
    9: "the smell is probably an impurity's, or is not firmly stated",
    10: "the note is called less present, occasional, or only a feeling",
    12: "reads like perfumery-book prose inside an HSDB record; no source is named (caution, not proof)",
}


def clean(v):
    return re.sub(r"\s+", " ", str(v if v is not None else "")).strip()


def eid(*x):
    return hashlib.sha1("|".join(clean(v) for v in x).encode()).hexdigest()[:12]


def main() -> int:
    want = {}
    for r in csv.DictReader(open(LIST, encoding="utf-8"), delimiter="\t"):
        sec = r["section"]
        if sec.startswith("1"):
            cat, why = "row-review", r["reason"]
            if r["evidence_id"] == "bbc5afb93812":
                cat = "licence"
        elif r["proposal"].startswith("remove"):
            n = int(sec.split("+")[0][2:])
            cat, why = "row-review-rule", QUESTIONS.get(n, "")
        elif sec == "2" and r["molecule"] in HOLD:
            cat, why = "wrong-structure", HOLD[r["molecule"]]
        else:
            continue
        book = BOOKS.get(r["source_id"])
        if book:
            cat, why = "third-party-quote", "relays the wording of a reference book"
        assert why, r
        want[r["evidence_id"]] = (cat, why, book)
    surf, found = st.load_tags(), set()

    whole, single = {}, collections.OrderedDict()
    for r in st.live_rows(st.REVIEW):
        if r.get("decision") != "approve":
            continue
        ds = [d.strip() for d in (r.get("tags") or r.get("descriptors") or []) if d.strip()]
        for m in [m.strip() for m in r.get("molecules") or [] if m.strip()]:
            hit = {}
            for d in ds:
                t = surf.get(d.lower())
                i = t and eid("patent-sentence", r["source_id"], r["sentence"], m, d, t)
                if i in want:
                    hit[d] = want[i]; found.add(i)
            if not hit:
                continue
            s = " ".join(r["sentence"].split())
            book = next((b for _, _, b in hit.values() if b), None)
            if book:
                assert set(hit) == {d for d in ds if d.lower() in surf}, (r["source_id"], ds, hit)
                whole.setdefault((r["source_id"], s), {"source_id": r["source_id"], "sentence": s, "reason": "third-party-quote",
                    "quoted_work": book, "molecules": [m], "decided": WHO, "note": "row review: the work is named outside this sentence or its citation was cut off"})
                continue
            by = collections.OrderedDict()
            for d, (c, w, _) in hit.items():
                by.setdefault((c, w), []).append(d)
            left = [d for d in ds if d.lower() in surf and d not in hit]
            if not left:                       # nothing countable remains: retire the words outside the vocabulary too
                by[next(iter(by))] += [d for d in ds if d not in hit]
            for (c, w), dd in by.items():
                single.setdefault((r["source_id"], s, m, w), {"source_id": r["source_id"], "sentence": s, "molecule": m,
                    "descriptors": dd, "reason": c, "why": w, "decided": WHO})

    files = {}
    for p in (st.PUBCHEM, st.PHYSDESC):
        out = []
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip() and not line.startswith('{"_comment"'):
                r = json.loads(line)
                lab = "HSDB" if p == st.PUBCHEM else (r.get("source_label") or "")
                i = eid("hsdb" if p == st.PUBCHEM else (lab or "physdesc").lower(), lab, r.get("quote"), r.get("molecule_name"), r.get("span"), r.get("tag"))
                if i in want and not r.get("excluded"):
                    c, w, _ = want[i]; found.add(i)
                    r.update(excluded=True, excluded_category=c, excluded_reason=w, excluded_on=DAY)
                    line = json.dumps(r, ensure_ascii=False)
            out.append(line)
        files[p] = "\n".join(out) + "\n"

    print(f"listed {len(want)}  matched {len(found)}  whole sentences +{len(whole)}  descriptor records +{len(single)} "
          f"({sum(len(x['descriptors']) for x in single.values())} descriptors)")
    print("by category", dict(collections.Counter(c for c, _, _ in want.values())))
    if set(want) - found:
        sys.exit(f"NOT MATCHED, nothing written: {sorted(set(want) - found)}")
    if "--write" not in sys.argv:
        print("dry run — nothing written"); return 0
    files[st.EXCLUSIONS] = st.EXCLUSIONS.read_text(encoding="utf-8").rstrip("\n") + "\n" + "".join(
        json.dumps(x, ensure_ascii=False) + "\n" for x in list(whole.values()) + list(single.values()))
    for p, text in files.items():
        shutil.copy2(p, p.with_name(p.name + ".bak-20261227"))
        p.write_text(text, encoding="utf-8")
        print("wrote", p.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())

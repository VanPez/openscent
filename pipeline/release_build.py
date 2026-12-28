#!/usr/bin/env python3
"""
release_build.py — the release export (v1.0.1 now; v1.0 is frozen and published): the CC0 corpus as flat, self-describing files.

    python3 pipeline/release_build.py                 # writes release/v1.0.1/ (refuses if it exists; never release/v1.0)
    python3 pipeline/release_build.py --out DIR [--force]
    python3 pipeline/release_build.py --final --force # the freeze: no '(candidate)'; clean tree only

Offline. Reads the same files status.py reads and counts the same way (it imports
status.py's own loaders and re-applies its row rules); it then RUNS status.py and refuses to
write anything unless the molecule total and the list of terms at the bar are identical. So the
release cannot drift from the one counter the project quotes.

WHAT IS IN v1.0 (Ivan, 2026-10-19): the CC0 corpus only. NOT in it: the Olfatorium layer
(licensed/, CC BY 4.0 with permission), the retired quoted-reference rows (counted in the README), anything
undecided or rejected.

Files written to the output directory
  molecules.tsv   one line per distinct molecule (full InChIKey, stereo kept; a molecule
                  whose name has no definite structure is identified by its name text and is
                  marked mintable=no)
  evidence.tsv    one line per approved (molecule span, descriptor span) pair: the verbatim
                  quote, source, scope and how the row was decided
  tags.tsv        the 67 vocabulary terms with their molecule counts and surface forms
  README.md       what the files are, definitions, licence, limits
  manifest.json   counts, status.py's headline lines, hashes of every input, git head
  SHA256SUMS      checksums of everything above

Nothing is generated: every descriptor span is a verbatim substring of its quote, and every patent-side
molecule span is one of its quote or, for a passage row, of its antecedent (checked before writing). A
database row's molecule comes from the PubChem compound identifier, so its name need not be in the quote;
the only derived columns are the structure fields, which come from names.jsonl (OPSIN, PubChem,
hand-authorised rewrites with reasons) or from the PubChem record of the compound identifier.
"""
from __future__ import annotations
import argparse, collections, csv, datetime, hashlib, importlib.util, json, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("status_mod", ROOT / "pipeline" / "status.py")
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)

N_TAGS, BAR = S.N_TAGS, S.BAR
VERSION = "1.0.1"
FROZEN = ("v1.0",)          # published on Zenodo: this script must never write there again
# US patents are not government works; USPTO: "the text and drawings of a patent are typically not subject to
# copyright restrictions" (limited exceptions: 37 CFR 1.71(d)-(e), 1.84(s)). Checked 2026-10-31.
PATENT_LICENCE = "https://www.uspto.gov/terms-use-uspto-websites"

# structures.py trust class -> (basis code, direct?)  "direct" = read from the name or the PubChem record as
# extracted; hand-derived = a rewrite / OCR repair / stereo-free reading (see README, 'Structures').
BASIS = {"verbatim": ("opsin-verbatim", True), "pubchem": ("pubchem-name", True),
         "repaired+witness": ("ocr-repair-witnessed", False), "rewritten": ("rewritten", False),
         "flat": ("flat-stereo", False)}


def clean(v) -> str:
    return re.sub(r"\s+", " ", str(v if v is not None else "")).strip()


def sha256(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    h.update(p.read_bytes())
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "release" / f"v{VERSION}"))
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--final", action="store_true",
                    help="the freeze: no '(candidate)' in the README; refuses unless the tree is clean")
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    if out.resolve() in {(ROOT / "release" / f).resolve() for f in FROZEN}:
        sys.exit(f"{out} is a published release and is not rewritten, not even with --force")
    if a.final:      # checked before anything is written; the output folder itself is left out, as below
        try:
            spec = [f":(exclude){out.resolve().relative_to(ROOT)}"]
        except ValueError:
            spec = []
        r = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no", "--", ".", *spec],
                           cwd=ROOT, capture_output=True, text=True)
        if r.returncode != 0 or r.stdout.strip():
            sys.exit("--final needs a clean tree (tracked files are modified, or git could not be read) — nothing was written")
    if out.exists() and any(out.iterdir()) and not a.force:
        sys.exit(f"{out} exists and is not empty — pass --force to overwrite (nothing was changed)")

    surf = S.load_tags()
    exkeys, parts = S.excluded_keys(), S.retired_descriptors()
    ident = S.load_identity()
    if not ident:
        sys.exit("corpus/structures/names.jsonl missing — run pipeline/structures.py first")
    pat_ik, known, pc_ik = ident

    names = {}
    for line in S.STRUCT.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            names[r["key"]] = r
    cid_rec = {}                                    # CID -> PubChem record (smiles, names)
    if S.SMILES_CACHE.exists():
        for cid, v in json.loads(S.SMILES_CACHE.read_text(encoding="utf-8")).items():
            cid_rec[int(cid)] = v
    if S.STRUCT_PC.exists():
        for cid, v in json.loads(S.STRUCT_PC.read_text(encoding="utf-8")).get("cids", {}).items():
            cid_rec.setdefault(int(cid), v)

    ev = []                                         # evidence records (name-keyed until identities are settled)
    unmapped = collections.Counter()

    def add(**kw):
        ev.append(kw)

    # ---- patent sentence rows (review.jsonl), approved and not retired
    retired = retired_part = 0
    for r in S.jsonl(S.REVIEW):
        if r.get("decision") != "approve":
            continue
        sent = r.get("sentence") or ""
        if (r.get("source_id"), " ".join(sent.split())) in exkeys:
            retired += 1
            continue
        live = S.without_retired(r, parts)
        retired_part += S.pairs([r]) - S.pairs(live)
        for r in live:
            mols = [m.strip() for m in (r.get("molecules") or []) if m.strip()]
            for d in (r.get("tags") or r.get("descriptors") or []):
                d = d.strip()
                tag = surf.get(d.lower())
                if tag is None:
                    if d:
                        unmapped[d.lower()] += 1
                    continue
                for m in mols:
                    add(side="patent", name=S.norm(m), mol=m, desc=d, tag=tag, quote=sent, antecedent="",
                        scope="sentence", stype="patent-sentence", source_id=r.get("source_id"),
                        docs=";".join(r.get("sources") or [r.get("source_id")]), url="", licence=PATENT_LICENCE,
                        how="human-approved", offset=r.get("char_offset"))

    # ---- database rows (HSDB; CAMEO/OSHA/NIOSH), counted exactly as status.py counts them
    for r in S.jsonl(S.PUBCHEM):
        if r.get("excluded"):
            continue
        t, m = (r.get("tag") or "").strip(), S.norm(r.get("molecule_name") or "")
        if t and m:
            how = ("rule-extracted; negation cue in quote, triaged before publication (triage_pubchem.py)"
                   if r.get("needs_review") else "rule-extracted; span verified against the stored quote")
            add(side="pubchem", name=m, mol=r.get("molecule_name"), desc=r.get("span"), tag=t, quote=r.get("quote"),
                antecedent="", scope="sentence", stype="hsdb", source_id="HSDB", docs="", url=r.get("source_url"),
                licence=r.get("license_url") or "", how=how, offset=r.get("span_offset"), cid=r.get("molecule_cid"))
    if S.PHYSDESC.exists():
        for r in S.live_rows(S.PHYSDESC):
            held = bool(r.get("needs_review"))
            if held and r.get("review_decision") != "approve":
                continue
            t, m = (r.get("tag") or "").strip(), S.norm(r.get("molecule_name") or "")
            if t and m:
                how = ("rule-extracted; held row approved by a human" if held
                       else "rule-extracted; span verified against the stored quote")
                add(side="pubchem", name=m, mol=r.get("molecule_name"), desc=r.get("span"), tag=t,
                    quote=r.get("quote"), antecedent="", scope="sentence",
                    stype=(r.get("source_label") or "physdesc").lower(), source_id=r.get("source_label") or "",
                    docs="", url=r.get("source_url"), licence=r.get("license_url") or "", how=how,
                    offset=r.get("span_offset"), cid=r.get("molecule_cid"))

    # ---- passage rows (narrow scope) and targeted rows, approved only
    if S.PASSAGE.exists():
        for r in S.jsonl(S.PASSAGE):
            if r.get("review_decision") != "approve":
                continue
            mol = (r.get("molecule") or "").strip()
            for d in (r.get("descriptors") or []):
                tag = surf.get(d.lower())
                if tag and mol:
                    add(side="patent", name=S.norm(mol), mol=mol, desc=d, tag=tag, quote=r.get("sentence"),
                        antecedent=r.get("antecedent") or "", scope="passage", stype="patent-passage",
                        source_id=r.get("source_id"), docs=r.get("source_id"), url="", licence=PATENT_LICENCE,
                        how="human-approved (human-resolved reference)", offset="")
    if S.TARGETED.exists():
        for r in S.jsonl(S.TARGETED):
            if r.get("review_decision") != "approve":
                continue
            mol = (r.get("molecule") or "").strip()
            for d in (r.get("descriptors") or []):
                tag = surf.get(d.lower())
                if tag and mol:
                    add(side="patent", name=S.norm(mol), mol=mol, desc=d, tag=tag, quote=r.get("sentence"),
                        antecedent="", scope="sentence", stype="patent-targeted", source_id=r.get("source_id"),
                        docs=r.get("source_id"), url="", licence=PATENT_LICENCE,
                        how="human-approved (found by targeted search)", offset="")

    # ---- identities, exactly status.py's rule
    name2cid = collections.defaultdict(set)
    for e in ev:
        if e["side"] == "pubchem" and e.get("cid"):
            name2cid[e["name"]].add(e["cid"])

    def identity(e):
        if e["side"] == "pubchem":
            iks = {pc_ik[c] for c in name2cid.get(e["name"], ()) if c in pc_ik}
            return min(iks) if iks else None
        return pat_ik.get(e["name"])

    mols = {}
    for e in ev:
        ik = identity(e)
        mid = ik if ik else "name:" + e["name"]
        e["mid"], e["ik"] = mid, ik
        m = mols.setdefault(mid, {"ik": ik, "spans": collections.Counter(), "tags": set(), "types": set(),
                                  "docs": set(), "n": 0, "cids": set(), "keys": set()})
        m["spans"][clean(e["mol"])] += 1
        m["tags"].add(e["tag"])
        m["types"].add(e["stype"])
        m["docs"].update(x for x in e["docs"].split(";") if x) if e["docs"] else m["docs"].add(e["url"])
        m["n"] += 1
        m["keys"].add(e["name"])
        if e.get("cid"):
            m["cids"].add(e["cid"])

    # ---- the self-check: refuse to write unless status.py agrees
    tagsets = collections.defaultdict(set)
    for e in ev:
        tagsets[e["tag"]].add(e["mid"])
    at_bar = sorted(t for t, s in tagsets.items() if len(s) >= BAR)
    res = subprocess.run([sys.executable, str(ROOT / "pipeline" / "status.py")], capture_output=True, text=True, check=True)
    m_tot = re.search(r"^COMBINED\s+(\d+) of (\d+)\s+(\d+) molecules", res.stdout, re.M)
    m_bar = re.search(r"AT THE BAR \((\d+)\):\n\s+(.+)", res.stdout)
    if not (m_tot and m_bar):
        sys.exit("could not read status.py's COMBINED line / at-the-bar list — export not written")
    want_tot, want_bar = int(m_tot.group(3)), sorted(x.strip() for x in m_bar.group(2).split(","))
    if len(mols) != want_tot or at_bar != want_bar:
        sys.exit(f"MISMATCH with status.py: export has {len(mols)} molecules and {len(at_bar)} terms at the bar; "
                 f"status.py says {want_tot} and {len(want_bar)}. Nothing written.")
    print(f"self-check OK: {len(mols)} molecules, {len(at_bar)} of {N_TAGS} terms at the bar — identical to status.py")

    # ---- molecule rows
    def structure_of(mid, m):
        """-> (smiles, basis list, strength, note)"""
        bases, smiles = [], None
        if m["ik"]:
            for c in sorted(m["cids"]):
                rec = cid_rec.get(c)
                if rec and rec.get("inchikey") == m["ik"]:
                    bases.append(("pubchem-cid", True))
                    smiles = smiles or rec.get("smiles")
            for k in sorted(m["keys"]):
                n = names.get(k)
                if n and n.get("trust") in BASIS and n.get("inchikey") == m["ik"]:
                    bases.append(BASIS[n["trust"]])
                    smiles = smiles or n.get("smiles")
            strength = "direct" if any(d for _, d in bases) else "hand-derived"
            return smiles or "", sorted({b for b, _ in bases}), strength, ""
        notes = sorted({("unresolved" if names[k]["trust"] == "none" else "held: " + names[k]["trust"])
                        for k in m["keys"] if k in names})
        return "", [], "none", "no definite structure (" + ("/".join(notes) or "not in names.jsonl") + "); counted by name text"

    mrows = []
    for mid, m in mols.items():
        smiles, bases, strength, note = structure_of(mid, m)
        label = ""
        for c in sorted(m["cids"]):
            rec = cid_rec.get(c) or {}
            label = rec.get("common_name") or rec.get("title") or rec.get("iupac_name") or ""
            if label:
                break
        spans = [s for s, _ in m["spans"].most_common()]
        if not label:                                # patent-side: the best-trusted spelling, then the commonest, then the longest
            rank = {"verbatim": 0, "pubchem": 1, "repaired+witness": 2, "flat": 3, "rewritten": 4}
            label = sorted(spans, key=lambda s: (rank.get((names.get(S.norm(s)) or {}).get("trust"), 9),
                                                 -m["spans"][s], -len(s), s))[0]
        mrows.append({
            "molecule_id": mid, "inchikey": m["ik"] or "", "connectivity_key": (m["ik"] or "")[:14], "label": label,
            "smiles": smiles, "structure_basis": ";".join(bases), "structure_strength": strength,
            "mintable": "yes" if m["ik"] else "no", "tags": ";".join(sorted(m["tags"])), "n_tags": len(m["tags"]),
            "n_evidence": m["n"], "n_documents": len(m["docs"]), "source_types": ";".join(sorted(m["types"])),
            "name_spellings": " | ".join(spans), "pubchem_cids": ";".join(str(c) for c in sorted(m["cids"])),
            "note": note})
    mrows.sort(key=lambda r: r["molecule_id"])

    erows = []
    for e in ev:
        eid = hashlib.sha1("|".join(clean(x) for x in (e["stype"], e["source_id"], e["quote"], e["mol"], e["desc"],
                                                       e["tag"])).encode()).hexdigest()[:12]
        erows.append({"evidence_id": eid, "molecule_id": e["mid"], "inchikey": e["ik"] or "", "tag": e["tag"],
                      "descriptor_span": clean(e["desc"]), "molecule_span": clean(e["mol"]), "quote": clean(e["quote"]),
                      "antecedent": clean(e["antecedent"]), "scope": e["scope"], "source_type": e["stype"],
                      "source_id": clean(e["source_id"]), "documents": e["docs"], "source_url": clean(e["url"]),
                      "licence_basis": clean(e["licence"]), "how_decided": e["how"]})
    erows.sort(key=lambda r: (r["molecule_id"], r["tag"], r["evidence_id"]))
    bad = [r["evidence_id"] for r in erows if r["descriptor_span"] not in r["quote"] or
           (r["source_type"].startswith("patent") and r["molecule_span"] not in (r["antecedent"] or r["quote"]))]
    if bad:
        sys.exit(f"{len(bad)} rows break the verbatim rule, e.g. {bad[:5]} — nothing written")
    seen = collections.Counter()
    for r in erows:                                  # identical assertions from two source records: keep both, make the id unique
        seen[r["evidence_id"]] += 1
        if seen[r["evidence_id"]] > 1:
            r["evidence_id"] += f"-{seen[r['evidence_id']]}"
    if len({r["evidence_id"] for r in erows}) != len(erows):
        sys.exit("evidence_id is not unique — nothing written")

    forms = collections.defaultdict(list)
    for f, t in surf.items():
        forms[t].append(f)
    trows = [{"tag": t, "molecules_v1_0": len(tagsets.get(t, ())), "at_bar_30": "yes" if len(tagsets.get(t, ())) >= BAR else "no",
              "surface_forms": ";".join(sorted(forms[t]))} for t in sorted(forms, key=lambda t: (-len(tagsets.get(t, ())), t))]
    if len(trows) != N_TAGS:
        sys.exit(f"vocabulary has {len(trows)} terms, expected {N_TAGS}")

    # ---- write
    out.mkdir(parents=True, exist_ok=True)

    def write_tsv(name, rows):
        with (out / name).open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
            w.writeheader()
            w.writerows(rows)

    write_tsv("molecules.tsv", mrows)
    write_tsv("evidence.tsv", erows)
    write_tsv("tags.tsv", trows)

    n_ik = sum(1 for r in mrows if r["mintable"] == "yes")
    n_conn = len({r["connectivity_key"] for r in mrows if r["connectivity_key"]})
    n_direct = sum(1 for r in mrows if r["structure_strength"] == "direct")
    n_hand = sum(1 for r in mrows if r["structure_strength"] == "hand-derived")
    n_none = len(mrows) - n_ik
    by_type = collections.Counter(r["source_type"] for r in erows)
    counts = {"molecules": len(mrows), "molecules_with_structure": n_ik, "molecules_connectivity_only": n_conn,
              "structure_direct": n_direct, "structure_hand_derived": n_hand, "molecules_name_only": n_none,
              "evidence_rows": len(erows), "evidence_by_source_type": dict(sorted(by_type.items())),
              "terms_at_bar": len(at_bar), "terms_total": N_TAGS, "unmapped_descriptor_pairs_skipped": sum(unmapped.values())}
    print(json.dumps(counts, indent=1))

    (out / "README.md").write_text((README if not a.final else README.replace(f"v{VERSION} (candidate)", f"v{VERSION}", 1)).format(
        molecules=len(mrows), with_structure=n_ik, name_only=n_none, direct=n_direct, hand=n_hand, conn=n_conn,
        evidence=len(erows), at_bar=len(at_bar), n_tags=N_TAGS, bar=BAR, at_bar_list=", ".join(at_bar),
        types="; ".join(f"{k} {v}" for k, v in sorted(by_type.items())), retired=retired,
        hsdb=by_type.get("hsdb", 0), flagged=sum(1 for r in S.live_rows(S.PUBCHEM) if r.get("reference_may_be_copyrighted")),
        retired_part=retired_part, excluded=sum(1 for p in (S.PUBCHEM, S.PHYSDESC) if p.exists() for r in S.jsonl(p) if r.get("excluded")),
        # singular or plural for the name-only count (one left after 9-nordrimanol, 2026-11-06)
        has_are=("has", "is") if n_none == 1 else ("have", "are"),
        mol_it=("molecule", "it is", "its") if n_none == 1 else ("molecules", "they are", "their")), encoding="utf-8")

    inputs = {}
    for p in (S.REVIEW, S.PUBCHEM, S.PHYSDESC, S.PASSAGE, S.TARGETED, S.EXCLUSIONS, S.STRUCT, S.STRUCT_PC, S.SMILES_CACHE,
              ROOT / "corpus" / "structures" / "rewrites.json", ROOT / "ontology" / "odor_terms.tsv"):
        if p.exists():
            inputs[str(p.relative_to(ROOT))] = sha256(p)

    def git(*args):
        try:
            return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
        except Exception:
            return None
    head = git("rev-parse", "HEAD")
    # the files this build just wrote are not inputs: leave the output folder out of the clean-tree count
    try:
        outspec = [f":(exclude){out.resolve().relative_to(ROOT)}"]
    except ValueError:
        outspec = []
    dirty = git("status", "--porcelain", "--untracked-files=no", "--", ".", *outspec)
    manifest = {"version": VERSION if a.final else VERSION + "-candidate", "built_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                "git_head": head, "tracked_files_modified_at_build": (len(dirty.splitlines()) if dirty is not None else None),
                "scope": "CC0 corpus only; the licensed layer, retired rows, rejected and undecided rows are not included",
                "counts": counts, "terms_at_bar": at_bar,
                "status_py_headline": {"COMBINED": m_tot.group(0), "at_the_bar": m_bar.group(0)},
                "inputs_sha256": inputs}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    sums = [f"{sha256(out / n)}  {n}" for n in ("molecules.tsv", "evidence.tsv", "tags.tsv", "README.md", "manifest.json")]
    (out / "SHA256SUMS").write_text("\n".join(sums) + "\n", encoding="utf-8")
    print(f"wrote {out}")
    return 0


README = """# OpenScent v1.0.1 (candidate) — the corpus as flat files

**CC0 1.0.** A structure–odour corpus built only from public-domain sources: United States patent text and
United States government databases (HSDB, CAMEO Chemicals, OSHA, NIOSH) read through PubChem. Every descriptor
in `evidence.tsv` is a verbatim substring of its `quote`; nothing is generated. Every patent-side molecule name is
too (for a `passage` row, of its `antecedent`). **A database row's molecule comes from the record's PubChem compound
identifier, not from the quote:** the quote is often the odour clause alone (`SWEET`), so the name can be absent from
it or differ in case.

| file | one line per | lines |
|---|---|---|
| `molecules.tsv` | distinct molecule | {molecules} |
| `evidence.tsv` | approved (molecule span, descriptor span) pair, with its quote and source | {evidence} |
| `tags.tsv` | vocabulary term | {n_tags} |
| `manifest.json` | — | counts, `status.py` headline lines, SHA-256 of every input, git head |
| `SHA256SUMS` | — | checksums of the files above |

## Counts (generated by `pipeline/release_build.py`, checked equal to `pipeline/status.py` before writing)

- **{molecules} molecules.** {with_structure} have a structure (`mintable = yes`), {conn} distinct by connectivity
  (enantiomers merged). {name_only} {has_are[0]} no definite structure and {has_are[1]} identified by name text (`mintable = no`).
- **{at_bar} of {n_tags} vocabulary terms** reach {bar} molecules: {at_bar_list}.
- Evidence rows by source type: {types}.

## What changed from v1.0

No quote, name or descriptor was added or removed; only structures changed. The evidence rows are the same {evidence}.

- **Isomers that v1.0 stored as one molecule are now separate.** Four pairs: the cis and trans quinazoline of
  US20120207697A1 (musk; amber), the exo and endo pentenol of US4000050A, the exo and endo propanol of US4000050A, and the
  cis and trans nitrile of US4193934A (fruity; citrus). For the quinazoline and the nitrile, names that state no isomer keep
  the unspecified structure as a third molecule.
- **Fifteen names had been read without some or all of the stereochemistry they state; it is now included.** Two of them also had a
  methyl group on the wrong carbon: `(3R,5Z)-methyl-cyclopentadec-5-en-1-one`, and the `3,4a,8,8a-tetramethyl` naphthalenone of
  US5114915A, a misprint in the patent for `3,4a,8,8-tetramethyl`.
- **One compound that was counted twice is now one** (US3914314A and a related patent, the cis hexahydro-pentamethyl-naphthalenone).
- Where a patent gives only a relative configuration (cis, trans, exo, endo), the structure is drawn as one of the two
  mirror images, because an InChIKey cannot say "relative". Do not read an absolute configuration from it.
- The column `molecules_v1_0` in `tags.tsv` keeps its name so that existing scripts work; it holds the counts of this version.

## Definitions

- **A molecule is a distinct full InChIKey, stereochemistry kept** (enantiomers can smell different). It is not a
  name spelling: patent-side names were resolved to structures (OPSIN offline, PubChem name lookup, and
  hand-authorised rewrites that each carry a stored reason in `corpus/structures/rewrites.json`); database rows are
  identified through their PubChem compound identifier. Two names are merged only when the structure is trusted.
- **`molecule_id`** is the InChIKey, or `name:<text>` for the molecules without a definite structure.
- **`structure_basis`**: `pubchem-cid` (PubChem record of the row's compound identifier), `opsin-verbatim` (OPSIN
  read the span as extracted), `pubchem-name` (PubChem name match), `ocr-repair-witnessed`, `rewritten`
  (hand-authorised reading). `flat-stereo` was used in v1.0 only.
  **`structure_strength`**: `direct` when at least one basis is `pubchem-cid`, `opsin-verbatim` or `pubchem-name`;
  `hand-derived` when it rests only on the other two; `none` otherwise. Counting only `direct` structures changes
  the number of terms at the bar (see the paper's Limitations).
- **`tag`** is one of the {n_tags} vocabulary terms; `descriptor_span` is the verbatim word that was mapped to it by
  the human-written table `ontology/odor_terms.tsv` (listed per term in `tags.tsv`). Descriptor words with no entry
  in that table are not in this release.
- **`how_decided`**: patent rows were decided one by one by a human against `REVIEW-RULES.md`; passage rows carry a
  human-resolved reference (`antecedent` holds the preceding sentence). **Database rows (HSDB, CAMEO, OSHA, NIOSH)
  were extracted by rule from the odour clause, each span checked against the stored quote; they were not decided
  one by one by a human.** Rows the rules flagged were held and decided by a human before counting, or triaged
  before publication, as the column says.
- `scope`: `sentence` (one sentence) or `passage` (the narrow, human-resolved two-sentence form).
- `documents`: every patent document that carries the same sentence (a sentence repeated across documents is one
  assertion, listed once).

## Limits you should know before using it

- The {name_only} {mol_it[0]} without a structure cannot be used for structure work; {mol_it[1]} kept because {mol_it[2]}
  descriptor evidence is valid and counted by `status.py`.
- {hand} molecules have a hand-derived structure only (a rewrite or an OCR repair). The
  readings are in `corpus/structures/`; question them first if a structure looks wrong.
- Some hand-made readings still leave out stereochemistry that the name states (for example `(E)-α-damascone`). They are
  less specific than the name; the reason is stored with each reading.
- Patent text carries OCR errors; spans are verbatim, so `molecule_span` can be misspelt while the molecule is right.
- The review queue was screened by a model after batch adjudication; rows it screened out were **left undecided, not
  rejected, and have not been read by a human**. Their absence is a recall limit, not a judgement.
- **HSDB rows:** {flagged} of the {hsdb} cite a work that a publisher-name check marks as possibly copyrighted (HSDB summarises
  published literature). They are kept because they are short factual odour phrases; four quotes that read
  like perfumery-book prose were retired as a precaution. The flag is stored per row in `corpus/rows/pubchem-rows.jsonl`.
- **Errors that remain:** every row was re-read by a language model on 2026-12-27 and the author decided on what it flagged. Of the
  rows that passed unflagged, a random 400 were read once more by the same model: 2 were clearly wrong (0.5 %, 95 % interval
  0.1-1.8 %) and are corrected here. Expect a small number of wrong rows; no independent reader has measured it.
- CC0 waives copyright, not patents: a molecule appearing here says nothing about live patent claims.
- Not in this release: the separately licensed Olfatorium descriptor layer (`licensed/`), {retired} retired patent rows
  (they relayed copyrighted reference works, or described an impure product), {retired_part} further patent (molecule, descriptor) pairs and {excluded} database rows that
  were retired as wrong, unsupported or without a definite structure, and every rejected or undecided row. All of them
  stay in `corpus/rows/`, each with its reason.

Source code: Apache-2.0, https://github.com/VanPez/openscent
"""

if __name__ == "__main__":
    raise SystemExit(main())

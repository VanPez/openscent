# OpenScent

**A permissively-licensed odour corpus, and an on-chain model trained on it.**

Every published structure–odour dataset of any size is encumbered. The standard QSOR training set is
assembled from GoodScents and Leffingwell; the Leffingwell corpus is CC-BY-NC and its files are now
access-restricted behind a non-commercial condition. That licence blocks commercial use, blocks tradeable
tokens, and — more importantly — blocks anyone else from building on the work.

OpenScent builds the corpus from scratch out of sources that carry no such restriction, publishes it CC0
with per-row provenance, and uses it to train a structure–odour model that runs verifiably on GenesisL1.

Three artifacts, one build:

| | What | Status |
|---|---|---|
| **Corpus** | molecule → odour-tag assertions, each backed by a verbatim quote from a public-domain source | **v1.0.1, 2026-12-28 — 1,614 molecules, 22 of 67 tags at ≥30** |
| **Model** | one-vs-rest GBDT per tag (GL1F), inference by `eth_call`, no state change | not started |
| **Paper** | first permissively-licensed odour corpus; verifiable SMILES→prediction path | data and methods papers drafted, not submitted |

Proposed by Mikhail Fedorov (GenesisL1) 2026-07-31. Built by vanpe.

---

## The rule everything depends on

> **Extract, never generate.** A model may only return text that appears verbatim in a source document.
> It never writes an odour word that isn't already there.

An LLM asked to *describe* a molecule's smell answers from training data that includes GoodScents and
Leffingwell — so the output is contaminated even when the input is public domain, and the contamination is
unauditable. This is not hypothetical: it is exactly how the descriptors in the sister project
(aroma-index) turned out to be model-generated with no traceable provenance.

So the pipeline separates three jobs: a model **locates** character spans, deterministic code **verifies**
they are verbatim, and a human-written lookup table **maps** span text to a tag. The model supplies
coordinates, never vocabulary.

Verification is a hard `assert`, not a review habit — see `named()` and the verbatim check in
`pipeline/harvest.py`. It has caught two real defects so far, both of which a reading pass had waved
through.

See `reports/phase0-1-pipeline.md` for the full design and the provenance schema.

---

## Where it actually stands (2026-12-28)

Run `python3 pipeline/status.py` for the live figures — it is the only counter, and the counts in this
block come out of it or out of the release it is checked against. Do not trust a figure quoted anywhere
else in this repo, including here, if it disagrees.

```
5,346 US patents        CPC C11B 9/00 (/low subtree) + A61Q 13/00, priority 2001+
4,676 candidate rows    extracted, one per molecule+descriptor sentence
2,306 decided by hand   1,123 approve (51 later retired whole, others in part) · 1,181 reject · 2 skip
   22 of 67 tags        at the 30-molecule bar
1,614 molecules         by structure: 848 from patents, 791 from US-government databases, 25 in both
4,064 evidence rows     2,400 from patents, 1,664 from the databases
```

The flat files are in [`release/v1.0.1/`](release/v1.0.1/README.md) (tag `v1.0.1`, 2026-12-28). **Use this version, not v1.0:**
v1.0 stored four pairs of isomers as one molecule each and had the wrong structure for some names. v1.0.1 corrects the structures
of 21 names; quotes, names and descriptors are the same. A published version is never edited; corrections go into a new one.

It is archived on Zenodo: [10.5281/zenodo.25725854](https://doi.org/10.5281/zenodo.25725854). The earlier
[`release/v1.0/`](release/v1.0/README.md) (tag `v1.0`, 1,609 molecules) is at
[10.5281/zenodo.25711293](https://doi.org/10.5281/zenodo.25711293).

**Cite as:** Pezzini, I. (2026). *OpenScent v1.0.1: a public-domain structure–odour corpus from US patents and US government
databases* (Version 1.0.1) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25725854

**The human-review queue is worked out.** By the review page's own rule, none of the 2,370 undecided rows
is productive. They were screened by a model and left undecided, not rejected; a person has not read them.

**Second source.** Odour text from four US-government databases, read through PubChem: HSDB (926 rows),
CAMEO Chemicals (381), OSHA (184) and NIOSH (173). PubChem returns the compound ID directly, so the patent
pipeline's most dangerous failure (an accurate odour description bound to the *wrong* molecule) is much
less likely there. **These rows were extracted by rule, not approved one by one by a person.** See
`reports/pubchem-source.md`.

**Every row was re-read on 2026-12-27.** Eight AI readers judged all 4,345 rows of the candidate separately; the 243
quotes they flagged were read again and the author decided on the resulting list. 266 rows were retired and 28
moved to a corrected structure, each with its reason in `corpus/`. Two tags fell below the bar (`acid`,
`aldehydic`). A random 400 of the rows that passed were
read once more on 2026-12-28: 2 were clearly wrong (0.5 %, 95 % interval 0.1-1.8 %) and are corrected. Some errors will remain.

**Filter precision ≈0.2**, established two independent ways (blind sampling, and back-solved across
the reviewed queue). The filter is a deliberately wide sieve, so precision here is *review cost*,
not a correctness claim. Two failure modes account for most of it: definitional claim language, and
descriptor-only headings, which structurally cannot name a molecule.

> **A figure that must never be quoted as the filter's precision: 0.82.** That is precision
> *within the productive subset* — the rows already known to carry both a name and a descriptor.
> Quoting it as the filter's precision overstates it four-fold.

**Proposal accuracy: 67%, measured blind.** Candidates are pre-labelled by an assistant and decided
by a human. Measured against decisions made *with* the proposals visible, agreement is 99.3% — that
number is anchoring, not accuracy. Withholding the proposals on 30 rows gives 67%. Nothing is
auto-accepted, and auto-reject is off.

**Every descriptor is verbatim**, a substring of its quote, checked mechanically on every run. So is every
patent-side molecule name (for the 16 two-sentence rows, in the sentence before). A database row's
molecule comes from its PubChem compound ID instead: the quote is often the odour clause alone, so the
name can be absent from it. Nothing is generated or paraphrased.

**Next:** the two papers. Sources are exhausted for the tags nearest the bar.

### Measured findings worth knowing

- **Yield is lower than assumed.** ≈0.2 clean assertions per patent at the v0 filter, against the 1–3
  guessed from hand-picked examples. The original projection was a **600–1,000 molecule** corpus; the
  patent side has landed at 848 and the combined figure at 1,614 — not Leffingwell's 3,500, but the
  largest anyone can use commercially, which is the point.
- **Measure yield before fetching, always.** Sampling a CPC class costs ~20 minutes and has twice
  changed the decision: C11B 9/00 sampled at 1.02 candidates/patent and doubled the corpus; A23L27/00
  sampled at 0.17 and was declined, saving a ~7-hour fetch for ~280 rows.
- **Note tiers are neither sourceable nor computable.** Across 60 patents there are **zero** per-compound
  tier assertions; patents use top/heart/base for accord architecture, never to classify a molecule. A
  fitted rule reproduces curated tiers at 56% under leave-one-out. The sister project replaced them with
  an honestly-named `volatility_band`.
- **Phase 0 is settled: 67 tags**, in `ontology/odor_terms.tsv` (116 surface forms, uniqueness
  asserted). Admitted on `docs >= 20` **and** `attestations >= 30`, where an attestation is a
  *distinct sentence* — a passage copied into 100 patents counts once (`pipeline/attest.py`). Four
  successive counters were needed to get that right; read the 2026-08-05 DEVLOG entry before adding
  a fifth.
- **The binding constraint is molecules, not vocabulary.** 29 further descriptor candidates passed
  the independence test and were still refused: the best reaches 8 molecules against a bar of 30, so
  admitting them would have turned 17-of-67 into 17-of-95 — same numerator, worse denominator.
  Evidence kept in `ontology/tag-candidates-5346.tsv` so it is not re-litigated.
- **Deodorant subclasses must be excluded at query time.** A61Q 13/00 includes patents describing smells
  they intend to destroy — malodour terms otherwise dominate the harvested vocabulary.

---

## Sources

| Source | Licence basis | Role | Status |
|---|---|---|---|
| USPTO patent full text | patent text, generally not subject to copyright (USPTO terms of use) | modern aroma chemicals, incl. captives documented nowhere else | **collected, 5,346 docs** |
| PubChem `Odor` (HSDB) | US Government work — public domain | common molecules, CID given so linkage is exact | **collected, 926 rows in v1.0.1** |
| PubChem `Physical Description` (CAMEO, OSHA, NIOSH) | US Government work | as HSDB | **collected, 738 rows in v1.0.1** |
| PubChem / FEMA GRAS | public domain / identifiers | CID·CAS·SMILES backbone; FEMA number as a selection layer | in use |
| Keller & Vosshall 2016 | CC0 | 480 molecules, calibrated human ratings | not yet ingested |
| Parry, Piesse (pre-1930) | expired copyright | historical materials | **checked and dropped** — see below |

**Nothing GoodScents- or Leffingwell-derived touches any phase.** Licence is recorded per row, not per
dataset, so a challenge to one source removes those rows rather than the corpus.

**On the pre-1930 literature:** dropped for redundancy, not licensing. Of 30 classic Parry-era synthetics,
**27 already have a PubChem odour row**, and the misses are naming artefacts (*heliotropin* is *piperonal*,
which is present). The scans are also poor — archive.org reports 24% of words below OCR confidence 30 —
and Piesse describes plant *materials* that never resolve to a structure. Full reasoning in the appendix of
`reports/pubchem-source.md`. Worth revisiting only if the ontology turns out vocabulary-starved.

---

## Layout

```
openscent/
  corpus/
    patent-ids.json   5,366 discovered ids (5,346 with a document) — expensive to rebuild, deliberately committed
    raw/              source documents as retrieved (gitignored: 173 MB)
    raw-pubchem/      PubChem annotation pages, committed so rows are checkable offline
    extracted/        candidate assertions + provenance, pre-tagging
  ontology/           the tag vocabulary + odor_terms.tsv (surface form -> tag)
  pipeline/           harvest.py · pubchem.py · score.py · heldout.py + test sets
  reports/            design docs, hand-run findings, source analyses
  DEVLOG.md           work log, newest at the bottom. START HERE.
```

## Running it

```bash
python3 pipeline/harvest.py status     # what is cached, what remains
python3 pipeline/harvest.py extract    # offline, re-runnable as the filter changes
python3 pipeline/score.py              # filter vs the (overfit) tuning set
python3 pipeline/pubchem.py fetch      # second source; polite, cached, resumable
python3 pipeline/heldout.py sample     # draw the blind evaluation set
```

`fetch` and `extract` are deliberately separate: the filter is not finished, and improving a regex must
never require re-downloading 5,346 documents.

The harvest host is referred to as `$OPENSCENT_HOST` throughout; set it in your shell.

## Related

- **aroma-index** — the curated index and pilot mint (99 curated + 218 licence-clean sourced molecules).
  Separate project, shares the licence discipline. Its `reports/license-scan.md` is the evidence base for
  why OpenScent exists.

## Licence

Three licences, split by what the file is:

| | Licence | Covers |
|---|---|---|
| **Data** | [CC0 1.0](LICENSE) | `corpus/`, `ontology/`, and every dataset derived from them (not `licensed/`) |
| **Code** | [Apache-2.0](LICENSE-CODE) | `pipeline/` and all other source |
| **Licensed layer** | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), with the rights holder's written permission | `licensed/` only |

**The licensed layer is not part of the corpus.** `licensed/` holds descriptor words used with a rights holder's written
permission (so far: Olfatorium), credited on every row. It sits outside `corpus/` on purpose: the CC0 corpus, its
releases and the MolNFT tokens contain none of it. See [licensed/README.md](licensed/README.md).

CC0 on the data is the whole point — no non-commercial clause, no share-alike, nothing
that blocks a commercial or tradeable derivative. Apache-2.0 on the code because CC0
addresses copyright but is silent on patents and warranty, which is what a company's
legal review actually asks about code.

Licence basis is recorded **per row, not per file**, so any row can be audited back to a
United States patent or US-government database (US patent full text; PubChem/HSDB). Rows
that cannot clear that bar are marked `excluded` with a reason and kept in place rather
than deleted — see `pipeline/triage_pubchem.py`.

**CC0 waives copyright, not patents.** This corpus is built from patent text. A molecule
appearing here says nothing about whether making, using or selling it infringes a live
claim. That question is separate and stays with the user.

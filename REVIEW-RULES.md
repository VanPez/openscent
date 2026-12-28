# Review rules — what makes a row

A row asserts: **this molecule smells of these descriptors**, and both must be verbatim in
one sentence. Everything below follows from that.

These were tacit until 2026-08-25, when a blind evaluation of Claude against Ivan's 300
decisions disagreed on 14 of 98 — and the disagreements were not noise. They were two
rules neither of us had written down, applied in opposite directions. Written rules are
the only defence against a corpus that means slightly different things in different weeks.

---

## The molecule

**A definite structure, or no row.**

The compound must be identifiable well enough for OPSIN to resolve it to a structure. A
name with an unspecified group is a family, not a molecule.

| | |
|---|---|
| REJECT | `7-alkoxy-3,7-dimethyloctan-2-ol` — alkoxy could be anything |
| REJECT | `alkyl 3-methoxy-3-methyl-1-butanol esters` |
| REJECT | `acetal of 2,4,7-decatrienal` — which acetal? |
| REJECT | "compounds having a X basic structure" — a scaffold |
| REJECT | "certain 3-isopropyl-1-methylcyclopentyl derivatives" |
| KEEP | `(1R,6S)-allyl 2,2,6-trimethylcyclohexanecarboxylate` — stereodescriptors are SPECIFIC |
| KEEP | `(1S*,2R*)-...` — relative stereochemistry is still definite |

Note the asymmetry: `(R)-` narrows a structure, `R-` as a variable group leaves it open.
Same letter, opposite effect.

**Trade names are not separate molecules.** Lilial™ and 3-(4-tert-butylphenyl)-2-
methylpropanal are one compound; recording both double-counts it. Prefer the systematic
name — it resolves.

---

## The mixture rule

**If the odour is attributed to a mixture, there is no row. Including a mixture of
stereoisomers of one compound.**

| | |
|---|---|
| REJECT | "the mixture of X and Y was described as having…" |
| REJECT | "a mixture of cis- and trans-X is described as…" |
| REJECT | "the mixture of (4R)- and (4S)-forms of X shows…" |
| REJECT | "the isomeric mixture of Structure 45 and 46…" |
| REJECT | "X **(E/Z of ~4:1)** was described as having…" — a ratio in brackets is still a blend |
| KEEP | "X, **and mixtures thereof**, exhibit…" — X is described in its own right |
| KEEP | "(Z)-enriched X has an expressive rose odour" — enriched is not mixed |

**The bracketed-ratio form is the one that looks like an exception and is not.**
`Ethyl nona-3,8-dienoate (E/Z of ~4:1)` reads as a compound with an analytical footnote,
the way "(97% pure)" would. It isn't: E and Z are two different substances, and the
sentence reports the smell of a jar containing 80% of one and 20% of the other. Settled
2026-08-29 after the grammatical difference was raised — the SUBJECT being the compound
rather than "the mixture of" does not change what was in the jar.

Note what rejecting it usually costs: nothing. A patent careful enough to state a ratio
almost always characterises the pure isomers separately elsewhere, and those rows are
strictly better. In the case that settled this, `(E)-` and `(Z)-non-3-enoate` each had
their own sentence two lines further down.

Settled 2026-08-25 in Ivan's favour. Claude argued a mixture of enantiomers of one
compound is still that compound; the counter-argument won: **enantiomers can smell
different** (carvone is the textbook case), so a 50:50 mixture's odour is not either one's
odour. The rule is about what the evidence supports, not about chemical identity.

The test: **could this odour belong to one component rather than the whole?** If yes,
the sentence does not tell you which.

---

## The attribution

The odour must belong to the MOLECULE, not to something the molecule is in or near.

| | |
|---|---|
| REJECT | "the composition/perfume oil has a … note" — composition-level |
| REJECT | "if X had been used instead, the composition would have acquired…" — counterfactual |
| REJECT | "this floral note is…" / "said ingredient" / "compound (7)" — anaphora, nothing named |
| REJECT | "starting materials: X and acetic anhydride" — reagents |
| REJECT | "towels washed with X exhibit a strong Florhydral note" — a precursor releasing something else |
| KEEP | "X is used to impart a fruity note" — the note originates in X |

"Imparts to a composition" is the hard case. Ask whether the descriptor originates in this
compound or emerges from the blend. "Blends well with", "emphasises", "harmonises",
"contributes to the top note" are blend effects. "Is used to impart a fruity note" is not.

---

## Descriptors

**A descriptor names a smell quality. Not a substance, not an intensity, not a judgement.**

| | |
|---|---|
| NOT a descriptor | `nitromusk`, `acetophenone`, `isoeugenol`, `damascone`, `Lilial`, `ionone`, `citronellol` — substances used as comparisons |
| NOT a descriptor | `weak`, `faint`, `strong`, `powerful`, `diffusive`, `long-lasting` — intensity |
| NOT a descriptor | `top note`, `bottom note`, `dry down` — position |
| NOT a descriptor | `beneficial`, `pleasant`, `elegant`, `attractive`, `feminine` — judgement |
| IS a descriptor | `rose`, `sandalwood`, `lily of the valley`, `linden`, `coconut` — flowers, woods, foods |

The line is substance vs source. **A compound named as a comparison is a reference point;
a plant or food named as a smell is a descriptor.** "Reminiscent of nitromusk" gives
nothing; "reminiscent of peonies" gives `peony` — but only when the sentence attributes
the smell, not merely the comparison.

Watch for the same word in two senses: "a hybrid **rose** that lacks fragrance" is a
plant, not an odour.

**Negation and comparison invert.** "less pyrazinic", "devoid of character", "without the
lactonic note" — capturing these asserts the opposite of the sentence.

### Settled in the full row review (Ivan, 2026-12-27)

**Exception to the substance rule: `camphor`, `chlorine` and `menthol` ARE descriptors** when a sentence uses them as
a smell ("camphor-like odour", "smells of chlorine"). Everyone knows these smells by the substance's name; they map to
`camphoraceous`, `chlorine` and `mint`. The exception is these three words only (and `camphery`). It does not cover a
molecule's own name ("L-menthol has…", "Camphor-2,3-dihydropyrazine") or a statement of content ("chlorine content").

| | |
|---|---|
| NOT a descriptor | `acid` in "acetic **acid** odour", "like hydrochloric **acid**" — part of a substance's name. `acid` alone ("an acid odour") is one |
| NOT a descriptor | a word inside another name: "**orange** flower", "**honey**suckle", "**sweet** flag" |
| NOT a descriptor | an adjective that describes the material: "**fresh** onion", "**dry** leaves", "**green** pepper" |
| NOT `violet` | "violet **leaves**" — the leaf smells green, not of the flower |
| NOT a descriptor | `neutral`; "aromatic **amine**-like" (a chemical class) |
| REJECT | taste, flavour, or a bare "character ... for use in citrus flavours" — not a smell |
| REJECT | a menu: "two or more of the impressions selected from …" |
| REJECT | "less present", occasional, or only a "feeling" |
| REJECT | the smell of a crude, impure or formulated product, or one the source gives only as possible ("may have") |
| KEEP | the smell of the "**technical**" grade, when the source gives it as the compound's |
| KEEP | "compositions containing as little as 0.01% of X" impart a note — the point is that X does it |

A record that does not say WHICH isomer it means (nitrotoluene, trichloronaphthalene), or that describes two isomers
together, has no definite structure: no row, even if PubChem picked one.

---

## Splits

One sentence, two compounds, DIFFERENT descriptions → **P** to split, then do each alone.
"X is floral whereas Y is fruity". Two compounds sharing ONE description → add both, approve
once.

---

## When in doubt

Reject. A missing row costs one row. A wrong row is indistinguishable from a right one
once it is in the corpus, and it is the thing the whole extract-never-generate rule exists
to prevent.

---

## Derivatives named as "the X of Y"

A patent often describes a compound without naming it directly, as a modification of one it
has just named. Whether that is a row depends on whether the phrase picks out **exactly one
substance**.

| | |
|---|---|
| KEEP | "the **acetate ester** of 1,5-dimethylcyclooct-1-en-5-ol" — acetylate the OH; one compound |
| KEEP | "the **propionate**/**formate** ester of X" — same |
| KEEP | "the corresponding **alcohol**/**aldehyde**" when only one such exists |
| REJECT | "the **acetal** of 2,4,7-decatrienal" — acetal with WHICH alcohol? a family |
| REJECT | "the **ester** of X" — which acid? |
| REJECT | "**derivatives** of X", "**substituted** X" |

The test: can you draw it without choosing anything? If a second decision is needed to
know what the substance is, it is a family.

**Record the whole phrase**, verbatim — `acetate ester of 1,5-dimethylcyclooct-1-en-5-ol`,
not the parent alcohol on its own. The parent is mentioned only to locate the derivative;
attributing the odour to it would name the wrong molecule. OPSIN will not parse the phrase,
so linkage has to rewrite it (`…-5-yl acetate`), but that is normalisation of extracted
text, not invention, and it happens after review.

---

## Passage scope (adopted 2026-09-24, narrow form)

A **passage row** is the one sanctioned exception to "both in one sentence". The molecule
is named in the sentence IMMEDIATELY BEFORE, and the odour sentence refers back to it
with an anaphor. A person decided what the anaphor means, so the row asserts a
**resolved reference**. That is a weaker claim than a sentence row, and it is kept
apart: `corpus/rows/passage-rows.jsonl`, built by `pipeline/passage_rows.py`, left out by
`status.py --sentence-scope`. Its precision is measured on its own and never borrowed
from sentence rows.

Anaphora in a sentence row is still a reject. The passage row is a separate record, not a
rescue of the sentence row.

| | |
|---|---|
| KEEP | PREV "…provides 1.76 g. of **X**." THIS "**This material** … having a tobacco-honey odor" |
| KEEP | PREV "The **X** of the formula II also has a musk-like odour…" THIS "**This compound** also displays tobacco notes." |
| REJECT | PREV "A cosmetic powder is prepared … with 0.25 g of X." THIS "**It** has an excellent … aroma" — *It* is the powder |
| REJECT | PREV names TWO compounds — which one? |
| REJECT | PREV is NMR/IR data, and the compound is named further back — window 1 only |
| REJECT | THIS says "the compound of formula I" / "the ketone of this invention" — a pointer, whatever PREV says |

The test: **with only these two sentences in front of you, could the anaphor refer to
anything other than the one compound PREV names?** If yes, reject.

Every other rule on this page applies unchanged: mixture, attribution, descriptors.
Spans stay verbatim, each in its own sentence: molecule in the antecedent; anaphor and
descriptors in the odour sentence.

## Quoted reference works (adopted 2026-09-26)

A US patent's own words are free; a copyrighted text the patent QUOTES is not. When the
sentence relays the descriptor wording of a named reference work — **Arctander** (*Perfume and
Flavor Chemicals*, 1969), **Fenaroli's Handbook**, **The Good Scents Company**, and since 2026-12-27
**Bauer, Garbe and Surburg** (*Common Fragrance and Flavor Materials*), and since 2026-12-28 **Müller**
(*Internationaler Riechstoff-Kodex*) — the row does
not ship, whether or not the words are in quotation marks. A reference work *is* its
descriptor wording.

**Kept:** a patent restating a research finding in its own words ("Ohloff et al. have reported
that 9-nordrimanol … produces an excellent amber odor"; "J. Agric. Food Chem., 2009 … has a
leather-like, phenolic and ink-like odor"). A fact reported by a paper is not the paper's
expression.

Applied without touching `review.jsonl`: `pipeline/exclude_quotes.py` lists the sentences in
`corpus/rows/exclusions.jsonl`, and `status.py` skips them ("retired"). First pass: 28
sentences, 30 approved rows; 27 of 67 tags at the bar before and after. When reviewing,
**reject** such a sentence outright.

**Watch for a citation that is cut off.** One quote ended in "odour (S." because the sentence splitter stopped there;
the patent goes on "(S. Arctander, …)". A quote that ends in an open bracket has to be read in the patent.

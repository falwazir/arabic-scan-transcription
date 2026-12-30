# Arabic Text Normalization — Reference

Codepoint tables, per-rule rationale, and the trade-offs behind each tier.
This document stands alone as a rule-set specification; `scripts/normalize.py`
is its executable form and `tests/vectors.json` its conformance suite.

## Contents

1. [The problem](#the-problem)
2. [The cardinal contract](#the-cardinal-contract)
3. [Rule catalog](#rule-catalog) (execution order, codepoints, rationale)
4. [Tier composition](#tier-composition)
5. [Lossy rules and their trade-offs](#lossy-rules-and-their-trade-offs)
6. [PDF and scraped-text pipelines](#pdf-and-scraped-text-pipelines)
7. [Out of scope](#out-of-scope)

## The problem

The same Arabic word legitimately appears in many byte forms:

| Surface form | Why |
|---|---|
| كَتَبَ vs كتب | Vocalized source text vs unvocalized query |
| ﻛﺘﺎﺏ vs كتاب | PDF extractors emit presentation-form codepoints |
| أحمد vs احمد | Users drop hamza seats on alef |
| مدرسه vs مدرسة | Final ه typed for ة (near-identical glyphs, pausal pronunciation) |
| مستشفي vs مستشفى | ي / ى keyboard interchange (esp. Egyptian layouts) |
| كتـــاب vs كتاب | Tatweel used for justification/emphasis |
| ا‌لكتاب vs الكتاب | Invisible zero-width/bidi characters from copy-paste |

Exact string matching fails on all of these. Normalization maps each
equivalence class to one canonical form.

## The cardinal contract

**Normalize identically at index time and query time. Never normalize for
display.** Keep the original text for rendering; derive a normalized shadow
copy for matching. Asymmetric normalization (only one side) silently breaks
recall; normalizing the display copy destroys vocalization users may need
(pedagogy, recitation, poetry meter).

## Rule catalog

Rules run in this fixed order. **NFKC runs first by design**: it composes
decomposed sequences and folds presentation forms so every later rule sees
canonical codepoints. (Example of why order matters: U+FE77, the presentation
form of fathatan, is only stripped because NFKC first maps it into the
U+064B–U+065F range.)

### 1. `fold_unicode` — NFKC normalization
Folds Arabic presentation forms A (U+FB50–U+FDFF) and B (U+FE70–U+FE7F,
U+FE80–U+FEFF glyph forms) to base letters, decomposes ligatures
(ﻻ → لا, ﷲ → الله), and canonically composes combining sequences
(ا + U+0654 → أ). Script-agnostic; also affects Latin compatibility
characters, which is desirable for mixed text.

### 2. `strip_controls` — invisible characters
| Codepoints | Characters |
|---|---|
| U+200B–U+200D | zero-width space, non-joiner, joiner |
| U+200E, U+200F | LRM, RLM |
| U+202A–U+202E | bidi embedding/override |
| U+2066–U+2069 | bidi isolates |
| U+FEFF | BOM / zero-width no-break space |

Ubiquitous in scraped and copy-pasted text; invisible, so failures they cause
are baffling to debug. Note: ZWNJ (U+200C) is meaningful in Persian
orthography; this rule set targets Arabic, where stripping it is safe for
matching.

### 3. `strip_tashkeel` — U+064B–U+065F
Tanwin (ً ٌ ٍ), short vowels (َ ُ ِ), shadda (ّ), sukun (ْ), and the
combining maddah/hamza marks (U+0653–U+0655) plus rare marks through U+065F.
The core rule: queries are typed bare; vocalization must not block matches.
Because NFKC runs first, combining hamza sequences compose into precomposed
letters (أ) *before* this strip — so at the light tier a decomposed أ and a
precomposed أ normalize identically instead of diverging.

### 4. `strip_dagger_alef` — U+0670
Superscript (dagger) alef, as in رحمٰن and هٰذا. Two modes:

- **strip** (default): remove it. Correct when both index and query pass
  through the same pipeline — the user types رحمن, the text has رحمٰن, both
  become رحمن.
- **to_alef**: map to plain ا (رحمٰن → رحمان). For *orthographic expansion*
  — matching against corpora that spell such words with a full alef, or
  generating spelling variants. Do not use asymmetrically.

The subtlety: in these words the dagger alef is the only long-vowel letter
present, so unlike ordinary tashkeel it carries lexical weight. Both handling
modes are defensible; picking one *deliberately and symmetrically* is what
matters.

### 5. `strip_tatweel` — U+0640
Kashida/tatweel: pure justification/emphasis, never lexical. Always safe.

### 6. `strip_quranic_marks` — U+06D6–U+06ED
Waqf (pause) marks, sajda signs, small high letters, end-of-ayah and rub
el-hizb signs. General MSA text quoting the Quran inherits these; stripping
is cheap insurance. (Full Uthmani-script handling — e.g. U+08D3–U+08FF
extended marks, small waw/ya semantics — is deliberately out of scope for
this general-purpose rule set.)

### 7. `normalize_alef` — variants → ا (U+0627)
| From | Codepoint | Name |
|---|---|---|
| آ | U+0622 | alef with madda |
| أ | U+0623 | alef with hamza above |
| إ | U+0625 | alef with hamza below |
| ٱ | U+0671 | alef wasla |

Users omit or misplace hamza seats constantly (احمد for أحمد, انترنت for
إنترنت). The single highest-recall rule after tashkeel stripping. Wasla is
included because it appears in classical/Quranic-adjacent text while users
type plain alef.

### 8. `normalize_alef_maqsura` — ى (U+0649) → ي (U+064A)
Keyboard layouts and regional conventions interchange final ى/ي freely.
Mildly lossy (على → علي merges "upon" with the name Ali) but essential:
without it, huge classes of final-ya words fail to match.

### 9. `normalize_taa_marbuta` — ة (U+0629) → ه (U+0647)
See [Lossy rules](#lossy-rules-and-their-trade-offs).

### 10. `fold_hamza` — aggressive tier
| From | To |
|---|---|
| ؤ (U+0624) | و (U+0648) |
| ئ (U+0626) | ي (U+064A) |
| ء (U+0621) | *(dropped)* |

Hamza seat choice follows rules many writers apply loosely (مسؤول/مسئول are
both attested). Folding maximizes recall on messy input but broadens
collisions — hence aggressive-only.

### 11. `normalize_digits` — aggressive tier
Arabic-Indic ٠–٩ (U+0660–U+0669) and Eastern Arabic-Indic ۰–۹
(U+06F0–U+06F9) → ASCII 0–9. Useful for dedup and mixed-source matching;
kept out of standard because some pipelines need the original digit script
preserved.

## Tier composition

Cumulative: light ⊂ standard ⊂ aggressive.

| Tier | Rules | Character |
|---|---|---|
| **light** | 1–6 | Lossless in practice; safe for any matching context |
| **standard** | 1–9 | The search workhorse; matches Lucene/Elasticsearch `arabic_normalization` |
| **aggressive** | 1–11 | Recall-maximizing; for fuzzy match and dirty data |

Per-rule overrides (`normalize(text, taa_marbuta=False)`) let you deviate
from a preset without abandoning it.

## Lossy rules and their trade-offs

**The general principle:** for search, a false negative hides a document
entirely; a false positive is one extra result that ranks lower and gets
skimmed past. Recall beats precision at the normalization layer — precision
is recoverable downstream (ranking), recall is not.

### ة → ه (rule 9)
Merges real minimal pairs: كرة (ball) / كره (hatred), جنة / جنه. Kept in
standard anyway because the misspelling direction (users typing ه for final
ة) is extremely frequent — the glyphs differ only by two dots and the pausal
pronunciation of ة *is* ه. Disable (`taa_marbuta=False`) for
exact-orthography applications.

### ى → ي (rule 8)
Merges على/علي and similar. Same recall logic; same override escape hatch.

### Hamza folding (rule 10)
Widest collision radius (ساءل/سال etc.), which is exactly why it lives in
aggressive rather than standard.

### Dagger alef (rule 4)
Not lossy per se, but the only rule with two correct answers; see its
catalog entry.

## PDF and scraped-text pipelines

Arabic PDF text layers routinely come out as presentation forms
(ﺍﻟﻜﺘﺎﺏ), salted with bidi controls, sometimes in visual rather than
logical order. This rule set repairs the first two automatically (rules 1–2).
It does **not** fix visual-order text or perform OCR — those are extraction
problems. Pipeline: extract (pdftotext/OCR) → verify logical order → this
normalizer → index. Keep the extracted original as `display_text`; index the
normalized copy as `search_text`.

## Out of scope

- **Morphology**: stemming, ال prefix removal, root extraction. Use
  camel-tools or Farasa; run them *after* this normalization.
- **Uthmani Quranic script**: beyond rule 6's insurance strip. Quran-specific
  search should use a dedicated rule set over U+08D3–U+08FF and the small
  letters' lexical roles.
- **Persian/Urdu/Ottoman**: letters like گ چ پ ژ ک ی (U+06CC) are not
  remapped. (Folding فارسی's U+06CC ی to Arabic ي is a common *extension*;
  it is omitted here to keep the core rule set strictly Arabic.)
- **Spell correction, transliteration, keyboard-layout repair.**

---
name: arabic-text-normalization
description: Normalize Arabic text for search, indexing, matching, and deduplication using a canonical, tested rule set (strip tashkeel, fold alef/hamza variants, taa marbuta, presentation forms, bidi controls). Use this skill whenever a task involves searching Arabic text, building an Arabic search index or matching pipeline, comparing or deduplicating Arabic strings, handling Arabic user queries, or cleaning Arabic text extracted from PDFs or web pages — even if the user doesn't say "normalize." Triggers include mentions of tashkeel, diacritics, harakat, alef variants, hamza, taa marbuta, "query doesn't match," or any Arabic search/RAG/index work. Do NOT hand-write Arabic codepoint ranges from memory; use the bundled module.
---

# Arabic Text Normalization

Arabic search breaks by default: users type without tashkeel (كتب), source
texts carry it inconsistently (كَتَبَ), PDFs emit presentation-form codepoints
(ﻛﺘﺎﺏ), and the same word appears with different alef/hamza spellings. This
skill provides a canonical, tested normalizer so you never re-derive Unicode
ranges by hand (off-by-one codepoint errors are silent and common).

## The cardinal contract

**Normalize identically at index time and query time. Never normalize for
display.** Store two fields per text unit:

- `display_text` — the untouched original (tashkeel intact, shown to users)
- `search_text` — `normalize(display_text)`, matched against `normalize(query)`

## Choosing a preset

| Situation | Preset |
|---|---|
| Building search / RAG / autocomplete (the usual case) | `standard` (default) |
| Exact-orthography matching (scholarly editions, citation checking) | `light` |
| Fuzzy matching, messy user input, dedup across sloppy sources | `aggressive` |

- **light** — lossless-in-practice cleanup: NFKC (presentation forms,
  ligatures), bidi/zero-width controls, tashkeel, dagger alef, tatweel,
  Quranic annotation marks.
- **standard** — light + alef variants (أ إ آ ٱ → ا), ى → ي, ة → ه. Matches
  Lucene/Elasticsearch `arabic_normalization`. ة → ه is deliberately lossy;
  see reference.md before disabling it.
- **aggressive** — standard + hamza folding (ؤ→و, ئ→ي, ء dropped) + Arabic
  digit → ASCII.

## Usage

```python
import sys; sys.path.insert(0, "<skill>/scripts")
from normalize import normalize

normalize("كَتَبَ")                            # -> "كتب"  (standard)
normalize(text, preset="aggressive")
normalize(text, taa_marbuta=False)             # per-rule override
normalize(text, dagger_alef="to_alef")         # رحمٰن -> رحمان
```

CLI (same knobs, `--no-<rule>` flags):

```bash
python3 scripts/normalize.py "نَصٌّ مُشَكَّل"
echo "text" | python3 scripts/normalize.py --preset aggressive
python3 scripts/normalize.py --no-taa-marbuta "مكتبة"
```

Zero dependencies (stdlib only). Copy `scripts/normalize.py` into the user's
project when they need it vendored; it is self-contained.

## Scope boundaries

- **In scope:** character-level normalization for matching.
- **Out of scope:** stemming, ال prefix removal, root extraction, morphology
  (point users to camel-tools), and PDF/OCR extraction itself. For PDF
  pipelines: extract text → this skill → index. NFKC + control stripping
  already repair the two most common extraction artifacts.

## Go deeper

- `reference.md` — full codepoint tables, per-rule rationale, lossy-rule
  warnings (the كرة/كره merge, dagger-alef subtlety, hamza trade-offs).
  Read it before changing tier composition or debugging a surprising match.
- `tests/vectors.json` — golden pairs; a port to another language must
  reproduce these exactly. Run `python3 tests/test_normalize.py` after any
  modification.

---
name: arabic-scan-transcription
description: Transcribe scanned Arabic books and PDFs into verified, fully vocalized digital text (tashkeel preserved) using a two-pass vision protocol with canonical-source verification for Quranic content. Use this skill whenever a task involves reading, digitizing, OCRing, or extracting text from scanned Arabic PDFs or images — dua books, awrad/ahzab, Quran anthologies, classical kutub, any Arabic scan without a text layer — even if the user says "OCR" or just "read this PDF." Triggers include Arabic PDFs where pdffonts shows no fonts, requests for accurate tashkeel/harakat capture, building searchable corpora from Arabic scans, or questions about what a scanned Arabic page says. Do NOT transcribe vocalized Arabic scans in a single pass; use this protocol.
---

# Arabic Scan Transcription

Turns scanned vocalized Arabic (no text layer) into a verified digital
corpus. Vision transcription of harakat is good but fallible; this skill's
value is the **verification protocol** that makes accuracy explicit instead
of assumed, plus canonical substitution that makes Quranic content exact by
construction.

## Confidence tiers (the honest-accuracy contract)

Every output unit carries one of:
- `canonical` — replaced from canonical source via citation match. Exact.
- `two_pass` — two image readings agree (or discrepancy resolved against
  the image). High confidence.
- `flagged` — residual ambiguity, candidates recorded for human review.

Never present transcription as more certain than its tier.

## Workflow — batch (primary)

```bash
# 0. Diagnose first: is it really scanned?
pdffonts book.pdf          # empty table -> scanned -> this skill
# 1. Rasterize (resumable; 200 DPI required for harakat on small pages)
pdfimages -list -f 1 -l 1 book.pdf   # note native x-ppi
python3 scripts/rasterize.py book.pdf --out work --dpi <native-ppi>
# 2. One-time canonical setup (network) — or use a Quran MCP per-verse
python3 scripts/fetch_quran.py --out work
```

Then per page: **read `references/transcription-protocol.md` and follow
it exactly** — pass 1 raw transcription from the image, pass 2 image
re-verification with grammatical/formulaic context, canonical substitution
for cited Quranic units:

```bash
python3 scripts/verify_quran.py --quran work/quran-simple.json \
    --surah "النمل" --ayah 19 --text "<pass-2 text>"
```

Append one JSONL record per unit (schema in the protocol doc), then:

```bash
python3 scripts/validate_output.py work/corpus.jsonl
```

Resume across sessions by skipping pages already in the JSONL. Budget 5–10
pages per chat session; use Claude Code for full-book runs.

## Workflow — interactive

For "what does page N say / explain this dua": rasterize the page at
200 DPI, apply both passes before answering. Do not answer
tashkeel-sensitive questions (iʿrab, exact wording, recitation) from a
single glance; for Quranic quotes, verify against canonical text before
quoting.

## Downstream integration

`search_text` is produced by the vendored `scripts/normalize.py`
(from the `arabic-text-normalization` skill, standard preset), so the
corpus drops directly into a search index: match normalized queries
against `search_text`, render `display_text`. Keep the two skills' rule
sets in sync if either is updated.

## Scope boundaries

- **In scope:** scanned/raster Arabic → verified vocalized text + search
  corpus; Quranic canonical substitution; flag-driven review workflow.
- **Out of scope:** PDFs *with* text layers (extract directly, then use
  `arabic-text-normalization`); translation and tafsir; typesetting or
  regenerating PDFs (use the `pdf` skill); hadith canonical sources
  (pattern documented in the protocol, corpus not bundled).

## Files

- `references/transcription-protocol.md` — **required reading before the
  first page**: pass definitions, confusion-pair checklist, flagging
  criteria, substitution rules, JSONL schema, session budgeting.
- `scripts/rasterize.py` — resumable pdftoppm wrapper + manifest.
- `scripts/fetch_quran.py` — one-time canonical Quran download (network).
- `scripts/verify_quran.py` — citation → canonical match/substitute
  (114 surah names + aliases, Arabic-digit citations, basmala handling).
- `scripts/upgrade_canonical.py` — batch-upgrade deferred quran units to
  canonical once the imla'i index exists (networked environment).
- `scripts/validate_output.py` — schema + recomputed search_text checks.
- `scripts/normalize.py` — vendored normalizer (dependency of the above).

# Verified Arabic scan transcription

Tools for turning scanned, fully vocalized Arabic books (no text layer) into
a digital corpus whose accuracy is stated explicitly instead of assumed.
There are two parts. Each is packaged as a Claude skill and usable on its own.

| Folder | What it is |
|---|---|
| [`arabic-scan-transcription/`](arabic-scan-transcription/) | A two-pass vision transcription protocol with verification scripts |
| [`arabic-text-normalization/`](arabic-text-normalization/) | A tested, zero-dependency Arabic normalizer for search and matching |

## Why this exists

Vision models read vocalized Arabic well, but not reliably. Diacritics
(harakat) are marks a few pixels wide, and a model that knows the genre can
produce fluent text that is not what the page prints. In one batch run a
model produced plausible content for 11 pages it had not actually read, and
the error was only caught on re-reading. Fluent output is not evidence of a
correct reading, so the protocol makes every unit earn its confidence.

## How the transcription protocol works

Every output unit carries one of three verification tiers:

- `canonical`: the unit is a cited Quranic passage and its text was replaced
  from a canonical source after a citation match. Exact by construction.
- `two_pass`: two readings of the page image agree, or the second pass
  resolved a difference against the image.
- `flagged`: ambiguity survived both passes. Candidate readings are recorded
  for a human reviewer.

Guards against whole-page confabulation (the "anchor" gate):

1. The page image must be freshly viewed before it is transcribed.
2. The printed page number is read from the image and checked against the
   expected sequence.
3. The first and last three words of the page are recorded in pass 1 and
   re-verified against the image in pass 2. If either anchor fails, the
   whole page transcript is void.

The full method, including the confusion-pair checklist and the JSONL record
schema, is in
[`references/transcription-protocol.md`](arabic-scan-transcription/references/transcription-protocol.md).

Scripts (`arabic-scan-transcription/scripts/`):

- `rasterize.py`: resumable page rasterizer with a manifest
- `fetch_quran.py`: one-time download of the canonical Quran text
- `verify_quran.py`: matches a transcribed quote to its cited verse
- `upgrade_canonical.py`: batch-upgrades deferred Quranic units
- `validate_output.py`: checks the corpus schema and recomputes `search_text`

## The normalizer

`arabic-text-normalization/scripts/normalize.py` is a single standard-library
Python file with three presets (`light`, `standard`, `aggressive`). It
strips diacritics, folds alef and hamza variants, and handles taa marbuta,
presentation forms and bidi controls, so that a query typed without
diacritics matches vocalized source text.

```python
from normalize import normalize
normalize("كَتَبَ")   # -> "كتب"
```

Run the tests (34 golden vectors plus property checks):

```bash
python3 arabic-text-normalization/tests/test_normalize.py
```

Rule tables and the reasoning behind each lossy rule are in
[`reference.md`](arabic-text-normalization/reference.md).

## What is not here

No book scans and no transcribed corpora are included. The repository holds
the method and the tooling only.

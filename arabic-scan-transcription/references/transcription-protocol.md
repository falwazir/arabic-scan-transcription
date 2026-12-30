# Two-Pass Transcription Protocol

The methodology for transcribing scanned vocalized Arabic with verifiable
accuracy. Read this in full before transcribing your first page.

## Why two passes

Single-pass vision transcription of vocalized Arabic is good but not
guaranteeable: harakat are 2–4 pixel marks whose identity depends on exact
placement, and scan noise creates genuine ambiguity. The protocol converts
"probably right" into three explicit tiers:

1. **canonical** — text replaced from a canonical source (Quranic quotes).
   Verified by construction. Trust: total.
2. **two_pass** — two independent readings agreed, or pass 2 resolved a
   discrepancy with image + context justification. Trust: high.
3. **flagged** — residual ambiguity survives both passes. Trust: needs a
   human eye; candidates recorded.

Never emit a record claiming more confidence than its tier earned.

## Pass 1 — raw visual transcription

**Anchor first — anti-confabulation gate.** Whole-page confabulation is a
real observed failure: a session produced plausible dua-book content for
pages it had not actually viewed, and the error was only caught on re-read.
Genre priors make hallucinated pages *fluent*, so discipline alone is not
enough. Before transcribing any unit:

1. The page image MUST be freshly viewed in the current session. Never
   transcribe a page whose image is not currently in context — not from
   memory of a previous session, not from expectation of what such books
   contain.
2. Read and record the **printed page number** (`book_page`) from the image
   and check it against the expected sequence (constant offset from PDF
   page across a book section). A break in the offset means you are not
   looking at the page you think you are — stop and re-rasterize.
3. Record the page's **first and last three words** as read from the image;
   these anchors stay in your working notes for the page. Pass 2 begins by
   re-verifying both anchors against the image — if either fails, the whole
   page transcript is void, not just the anchor.

Then read the page image at full attention, transcribing exactly what is
printed:

- Work top-to-bottom; preserve unit boundaries (see Segmentation below).
- Transcribe **all** tashkeel as printed, including shadda, tanwin, sukun,
  dagger alef. Do not "correct" the source's vocalization to what grammar
  says it should be — record what is printed. (Divergence between the two is
  pass-2 business.)
- Record structural elements: ornamental quote brackets (﴿ ﴾ or similar),
  citation tags like [النمل: ١٩], headers, printed page numbers, footnote
  markers and footnote text.
- Where a mark is genuinely illegible at first reading, write the best
  candidate and note the location — do not silently guess-and-forget.

## Pass 2 — image re-verification with context engaged

Pass 2 is a **re-reading of the image against the pass-1 transcript**, not a
text polish. Every correction must be justifiable from the image; context
generates *hypotheses*, the image *adjudicates*. This ordering prevents the
failure mode where fluent-sounding text drifts away from what is printed
(confabulation drift).

Checklist, applied line by line:

**Grammatical (iʿrab) consistency** — case endings after prepositions and
in idafa chains; the munada after يا; verb mood after أن/لن/لم; agreement
in gender/number. A printed damma where grammar demands kasra is *either*
a pass-1 misread (common) or a genuine feature of the source (rare) —
re-examine the pixels and decide.

**Formulaic priors** — dua registers are highly formulaic (اللهم إني أسألك،
سبحانك لا إله إلا أنت، اللهم صل على...). A transcription deviating from a
formula is suspect; check the image closely. If the image clearly prints the
deviation, keep it (books do vary formulas).

**Prosodic structure** — saj (rhymed prose) and parallel clauses constrain
endings; a clause breaking an established rhyme or symmetry pattern warrants
a re-look.

**Known confusion pairs** — re-examine every instance of:

| Pair | Failure mode |
|---|---|
| fatha ـَ vs dagger alef ـٰ | length vs stroke weight in worn print |
| kasra under letter vs under shadda | placement shifts the reading |
| tanwin ً ٌ ٍ vs single haraka + noise | speck merges into a second mark |
| sukun ْ vs small circle noise / ring of ة | |
| ة vs ه final | two dots lost to scan threshold |
| ب ت ث ن ي medial | dot count/position under noise |
| ج ح خ, ع غ, ر ز, د ذ, س ش | single-dot discrimination |
| hamza seat: أ إ ؤ ئ ء | small glyph, frequently misassigned |
| ال vs لا ligature in dense settings | |

**Numerals and citations** — Arabic-Indic digits in citations (١٩ vs ١٧)
and page numbers; a wrong digit silently corrupts the canonical layer.

Log every pass-2 correction in the record's `corrections` array:
`{"pass1": "...", "pass2": "...", "reason": "image re-read: kasra not tanwin"}`.

## Flagging criteria

Flag (verification tier `flagged`) when, after both passes:
- two readings remain visually plausible and context does not decide;
- print damage/blur makes any mark unrecoverable;
- the printed text contradicts strong grammatical expectation *and* the
  image is not clean enough to be sure it really prints that.

Flag format: `{"at": "quote of surrounding words", "issue": "...",
"candidates": ["readingA", "readingB"]}`. Flags are cheap; wrong confident
text in a devotional corpus is expensive. When in doubt, flag.

## Canonical substitution layer (Quranic content)

**Edition matters.** The canonical index must be an **imla'i** (standard
orthography) edition — `fetch_quran.py` pins `quran-simple` for this reason.
Uthmani-orthography sources (most recitation-oriented APIs, including
Tarteel's ayah text) print وَٰلِدَىَّ / صَـٰلِحًا where typeset books print
وَالِدَيَّ / صَالِحًا; skeleton matching across editions produces spurious
mismatches. When falling back to an Uthmani source in a sandboxed session,
use it to *locate and confirm* the verse (citation + visible-text agreement)
but expect `mismatch` verdicts from the mechanical comparison; defer the
substitution to the batch environment with the imla'i index. Beware also
mutashabihat: near-identical passages recur across surahs (e.g. the
رب أوزعني fragment in 27:19 and 46:15) — the citation, not text search,
is the authority for which occurrence is meant.

1. Detect Quranic units: ornamental brackets and/or a [سورة: آية] citation.
2. Parse the citation (surah name, ayah or range — Arabic digits fine).
3. Run `scripts/verify_quran.py` with the pass-2 text.
4. **exact / partial** → set `display_text` to `canonical_display` from the
   verifier (trim to the quoted span for partials), `verification:
   "canonical"`. The transcription served only to locate and confirm the
   quote; canonical text is strictly better than any transcription.
5. **mismatch** → do NOT substitute. Re-examine: usually a misread citation
   digit or surah name, sometimes a mis-segmented quote boundary. If the
   mismatch survives re-inspection, emit the transcription with
   `verification: "flagged"` and the divergence detail as a flag. (Books do
   occasionally misprint citations; the flag records that honestly.)

The same pattern extends to other canonical corpora (hadith collections,
published critical editions) when a reliable digital source is available:
locate by transcription, verify by skeleton match, substitute canonical.

## Segmentation

One record per **dua unit** — this book prints one dua per paragraph with
ornamental separators, which maps directly. Headers get their own records
(`unit_type: "header"`); editorial/commentary prose is `prose`; Quranic
quotes embedded inside a larger dua stay inside the dua's record UNLESS
they are printed as standalone quote-units (as on Quran-anthology pages),
in which case each is its own `quran` record. Record printed page number
as `book_page` alongside PDF `page`.

## Record schema (JSONL, one object per line)

```json
{
  "id": "p025-u03",
  "page": 25,
  "book_page": 23,
  "unit_type": "quran | dua | prose | header",
  "display_text": "full vocalized text (tashkeel preserved)",
  "search_text": "normalize(display_text, preset='standard')",
  "citation": {"surah": "النمل", "surah_num": 27, "ayah_start": 19, "ayah_end": 19},
  "verification": "canonical | two_pass | flagged",
  "corrections": [{"pass1": "...", "pass2": "...", "reason": "..."}],
  "flags": [{"at": "...", "issue": "...", "candidates": ["...", "..."]}]
}
```

`citation`, `corrections`, `flags`, `book_page` are optional where
inapplicable. `search_text` must be mechanically derived — never hand-write
it. Run `validate_output.py` after every batch; it recomputes and checks.

## Session budgeting (batch mode)

**Match render DPI to the source.** Before rasterizing, check the native
resolution of the embedded scans: `pdfimages -list -f 1 -l 1 book.pdf`
(the x-ppi/y-ppi columns). Rendering below native resolution discards
detail — on a 300-ppi source, a 200 DPI render throws away a third of the
pixels, which is precisely the margin that decides small-print harakat.
Use `--dpi` = native ppi. For individual problem regions (footnotes,
damaged areas), extract the embedded image losslessly instead of
re-rendering: `pdfimages -png -f N -l N book.pdf out/native-pN` — this is
the true ceiling; if a mark is unreadable there, it is unrecoverable and
the flag stands.

A dense page costs roughly: 1 rasterized image (~1.5–2K tokens at 200 DPI)
+ two full readings + verification calls. Budget **5–10 pages per chat
session**; the JSONL is the resume point (skip pages whose ids exist).
For a full book run, prefer Claude Code where the loop can run
long-lived; the scripts are identical.

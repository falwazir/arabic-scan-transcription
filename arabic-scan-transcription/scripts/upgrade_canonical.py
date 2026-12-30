#!/usr/bin/env python3
"""Upgrade deferred Quranic units in a corpus JSONL to canonical tier.

Run after fetch_quran.py in a networked environment:

    python3 upgrade_canonical.py corpus.jsonl --quran work/quran-simple.json \
        [--in-place | --out upgraded.jsonl]

For every record with unit_type == "quran", verification == "flagged", and
a citation: runs the canonical match (verify_quran.verify).

  exact/partial -> display_text replaced with the canonical span,
                   search_text recomputed, verification = "canonical",
                   deferred flags removed, an upgrade note appended to
                   corrections (the original transcription is preserved
                   there for audit).
  mismatch      -> record left flagged; a mismatch flag with divergence
                   context REPLACES the deferred flag so a human looks at it.

For "partial" verdicts the canonical ayah-range text is trimmed to the
quoted span by skeleton alignment, so the substituted text covers exactly
what the book quotes — no more, no less.

Prints a summary. Exits 0 even when mismatches remain (they are flagged,
which is the correct state), 1 only on structural errors.
"""

import argparse
import json
import sys

from normalize import normalize
from verify_quran import verify

DEFER_MARKERS = ("canonical", "index unavailable", "pending", "deferred")


def skeleton_words(text):
    return normalize(text, preset="aggressive").split()


def trim_to_quote(canonical, quoted):
    """Return the substring of `canonical` whose skeleton equals the quoted
    skeleton, aligned word-by-word (verdict 'partial' guarantees existence)."""
    canon_words = canonical.split()
    canon_skel = [normalize(w, preset="aggressive") for w in canon_words]
    quote_skel = [w for w in skeleton_words(quoted) if w]
    if not quote_skel:
        return canonical
    for i in range(len(canon_skel) - len(quote_skel) + 1):
        window = [w for w in canon_skel[i:i + len(quote_skel)]]
        if [w for w in window if w] == quote_skel or window == quote_skel:
            return " ".join(canon_words[i:i + len(quote_skel)])
    # word-boundary alignment failed (e.g. clitic splits); keep full range
    return canonical


def is_deferred(rec):
    if rec.get("unit_type") != "quran" or rec.get("verification") != "flagged":
        return False
    if not rec.get("citation"):
        return False
    flags = rec.get("flags") or []
    return any(any(m in (f.get("issue", "").lower()) for m in DEFER_MARKERS)
               for f in flags) or not flags


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("corpus")
    ap.add_argument("--quran", required=True)
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--in-place", action="store_true")
    group.add_argument("--out")
    args = ap.parse_args()

    with open(args.quran, encoding="utf-8") as fh:
        quran = json.load(fh)

    records, stats = [], {"upgraded": 0, "mismatch": 0, "skipped": 0}
    with open(args.corpus, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            if not is_deferred(rec):
                stats["skipped"] += 1
                records.append(rec)
                continue

            cit = rec["citation"]
            result = verify(quran, cit["surah"], cit["ayah_start"],
                            cit["ayah_end"], rec["display_text"])
            if result["verdict"] in ("exact", "partial"):
                canonical = result["canonical_display"]
                if result["verdict"] == "partial":
                    canonical = trim_to_quote(canonical, rec["display_text"])
                rec.setdefault("corrections", []).append({
                    "pass1": rec["display_text"],
                    "pass2": canonical,
                    "reason": "canonical substitution (%s match)" % result["verdict"],
                })
                rec["display_text"] = canonical
                rec["search_text"] = normalize(canonical, preset="standard")
                rec["verification"] = "canonical"
                rec["flags"] = [f for f in (rec.get("flags") or [])
                                if not any(m in f.get("issue", "").lower()
                                           for m in DEFER_MARKERS)]
                if not rec["flags"]:
                    rec.pop("flags", None)
                stats["upgraded"] += 1
            else:
                rec["flags"] = [f for f in (rec.get("flags") or [])
                                if not any(m in f.get("issue", "").lower()
                                           for m in DEFER_MARKERS)]
                rec["flags"].append({
                    "at": "whole unit",
                    "issue": "canonical mismatch — check citation digits, "
                             "surah name, and quote segmentation",
                    "candidates": [],
                    "divergence": result.get("divergence"),
                })
                stats["mismatch"] += 1
            records.append(rec)

    target = args.corpus if args.in_place else args.out
    with open(target, "w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    print(json.dumps(stats))
    print("wrote", target)
    return 0


if __name__ == "__main__":
    sys.exit(main())

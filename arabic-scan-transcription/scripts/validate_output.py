#!/usr/bin/env python3
"""Validate a transcription corpus JSONL file.

    python3 validate_output.py corpus.jsonl

Checks per record:
- required fields present, enums valid
- search_text == normalize(display_text) at standard preset (recomputed)
- quran records carry a citation and a canonical/flagged verification
- flagged records carry at least one flag entry

Prints a summary (units by type, verification tier counts, flag count).
Exit 1 on any structural failure.
"""

import json
import sys

from normalize import normalize

REQUIRED = ("id", "page", "unit_type", "display_text", "search_text",
            "verification")
UNIT_TYPES = {"quran", "dua", "prose", "header"}
VERIFICATION = {"canonical", "two_pass", "flagged"}


def main(path):
    errors = []
    stats = {"units": 0, "by_type": {}, "by_verification": {}, "flags": 0}
    seen_ids = set()

    with open(path, encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError as exc:
                errors.append("line %d: bad JSON (%s)" % (line_no, exc))
                continue

            where = "line %d (%s)" % (line_no, rec.get("id", "?"))
            for field in REQUIRED:
                if field not in rec:
                    errors.append("%s: missing %s" % (where, field))
            if rec.get("id") in seen_ids:
                errors.append("%s: duplicate id" % where)
            seen_ids.add(rec.get("id"))
            if rec.get("unit_type") not in UNIT_TYPES:
                errors.append("%s: bad unit_type %r" % (where, rec.get("unit_type")))
            if rec.get("verification") not in VERIFICATION:
                errors.append("%s: bad verification %r" % (where, rec.get("verification")))

            display = rec.get("display_text", "")
            expected = normalize(display, preset="standard")
            if rec.get("search_text") != expected:
                errors.append("%s: search_text != normalize(display_text, standard)"
                              % where)

            if rec.get("unit_type") == "quran":
                if not rec.get("citation"):
                    errors.append("%s: quran unit missing citation" % where)
                if rec.get("verification") == "two_pass":
                    errors.append("%s: quran unit should be canonical or flagged, "
                                  "not two_pass (run verify_quran.py)" % where)
            if rec.get("verification") == "flagged" and not rec.get("flags"):
                errors.append("%s: flagged but no flags[] entries" % where)

            stats["units"] += 1
            stats["by_type"][rec.get("unit_type")] = \
                stats["by_type"].get(rec.get("unit_type"), 0) + 1
            stats["by_verification"][rec.get("verification")] = \
                stats["by_verification"].get(rec.get("verification"), 0) + 1
            stats["flags"] += len(rec.get("flags") or [])

    print(json.dumps(stats, ensure_ascii=False, indent=1))
    if errors:
        print("\n%d error(s):" % len(errors), file=sys.stderr)
        for err in errors:
            print(" -", err, file=sys.stderr)
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: validate_output.py corpus.jsonl")
    sys.exit(main(sys.argv[1]))

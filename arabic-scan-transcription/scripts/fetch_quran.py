#!/usr/bin/env python3
"""Fetch a canonical vocalized Quran text and build the local index used by
verify_quran.py. Run once per work directory (network required).

    python3 fetch_quran.py --out workdir

Primary source: alquran.cloud API edition "quran-simple" (vocalized,
imla'i orthography — matches modern typeset books like the target scans
better than Uthmani orthography does).

Output: workdir/quran-simple.json
    {"1": ["ayah 1 text", "ayah 2 text", ...], "2": [...], ...}

If this environment has no network access (e.g. a sandboxed chat session),
this script cannot run; in that case fetch individual verses through a
connected Quran MCP (e.g. Tarteel) or supply a pre-built quran-simple.json.
No Python deps (stdlib urllib).
"""

import argparse
import json
import os
import sys
import urllib.request

API = "https://api.alquran.cloud/v1/quran/quran-simple"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="work directory")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    target = os.path.join(args.out, "quran-simple.json")
    if os.path.exists(target):
        print("already present:", target)
        return 0

    print("fetching", API)
    with urllib.request.urlopen(API, timeout=120) as resp:
        payload = json.load(resp)
    if payload.get("code") != 200:
        sys.exit("API error: %s" % payload.get("status"))

    quran = {}
    for surah in payload["data"]["surahs"]:
        quran[str(surah["number"])] = [a["text"] for a in surah["ayahs"]]

    count = sum(len(v) for v in quran.values())
    if count != 6236:
        sys.exit("sanity check failed: got %d ayahs, expected 6236" % count)

    with open(target, "w", encoding="utf-8") as fh:
        json.dump(quran, fh, ensure_ascii=False)
    print("wrote %s (%d surahs, %d ayahs)" % (target, len(quran), count))
    return 0


if __name__ == "__main__":
    sys.exit(main())

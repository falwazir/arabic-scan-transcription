#!/usr/bin/env python3
"""Rasterize a scanned Arabic PDF for two-pass vision transcription.

Resumable: already-rendered pages are skipped. Writes pages/manifest.json
recording DPI, page count, and file map so downstream steps are reproducible.

Usage:
    python3 rasterize.py BOOK.pdf --out workdir [--dpi 200] [--from N] [--to M]

Requires poppler-utils (pdftoppm, pdfinfo) on PATH. No Python deps.
"""

import argparse
import json
import os
import re
import subprocess
import sys


def page_count(pdf_path):
    out = subprocess.run(["pdfinfo", pdf_path], capture_output=True,
                         text=True, check=True).stdout
    match = re.search(r"^Pages:\s+(\d+)", out, re.M)
    if not match:
        raise RuntimeError("could not read page count from pdfinfo")
    return int(match.group(1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--out", required=True, help="work directory")
    ap.add_argument("--dpi", type=int, default=200,
                    help="200 recommended: small pages + harakat need it")
    ap.add_argument("--from", dest="first", type=int, default=1)
    ap.add_argument("--to", dest="last", type=int, default=None)
    args = ap.parse_args()

    pages_dir = os.path.join(args.out, "pages")
    os.makedirs(pages_dir, exist_ok=True)

    total = page_count(args.pdf)
    last = min(args.last or total, total)
    pad = len(str(total))

    manifest_path = os.path.join(pages_dir, "manifest.json")
    manifest = {"pdf": os.path.abspath(args.pdf), "dpi": args.dpi,
                "total_pages": total, "pages": {}}
    if os.path.exists(manifest_path):
        with open(manifest_path, encoding="utf-8") as fh:
            manifest = json.load(fh)
        if manifest["dpi"] != args.dpi:
            sys.exit("manifest DPI %s != requested %s; use a fresh --out"
                     % (manifest["dpi"], args.dpi))

    rendered = skipped = 0
    for page in range(args.first, last + 1):
        key = str(page)
        expect = os.path.join(pages_dir, "page-%0*d.jpg" % (pad, page))
        if manifest["pages"].get(key) and os.path.exists(expect):
            skipped += 1
            continue
        subprocess.run(
            ["pdftoppm", "-jpeg", "-r", str(args.dpi),
             "-f", str(page), "-l", str(page),
             args.pdf, os.path.join(pages_dir, "page")],
            check=True,
        )
        if not os.path.exists(expect):
            raise RuntimeError("expected %s not produced" % expect)
        manifest["pages"][key] = os.path.basename(expect)
        rendered += 1
        with open(manifest_path, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, ensure_ascii=False, indent=1)

    print("rendered %d page(s), skipped %d (already present); manifest: %s"
          % (rendered, skipped, manifest_path))


if __name__ == "__main__":
    main()

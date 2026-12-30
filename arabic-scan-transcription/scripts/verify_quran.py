#!/usr/bin/env python3
"""Verify a transcribed Quranic quote against canonical text by citation,
and return the canonical text for substitution.

    python3 verify_quran.py --quran workdir/quran-simple.json \
        --surah "النمل" --ayah 19 --text "رب أوزعني أن أشكر..."
    echo "TEXT" | python3 verify_quran.py --quran Q.json --surah النمل --ayah 19
    python3 verify_quran.py --quran Q.json --surah "الروم" --ayah 17-19 --text "..."

Matching is done on aggressive-preset skeletons (see normalize.py in this
directory): tashkeel, alef/hamza variants, and digits are all folded, so
only real letter-level divergences are reported.

Verdicts (JSON on stdout):
    exact    — quoted skeleton == canonical skeleton (after optional
               basmala-prefix handling for ayah 1 quotes)
    partial  — quoted skeleton is a contiguous substring of the canonical
               skeleton (books often quote fragments)
    mismatch — letter-level divergence; first divergence point reported

On exact/partial the output includes canonical_display: the canonical
vocalized text, which SHOULD REPLACE the transcription in the corpus
(verified-by-construction beats verified-by-eyeball).
"""

import argparse
import json
import sys

from normalize import normalize

SURAHS = [
    "الفاتحة", "البقرة", "آل عمران", "النساء", "المائدة", "الأنعام",
    "الأعراف", "الأنفال", "التوبة", "يونس", "هود", "يوسف", "الرعد",
    "إبراهيم", "الحجر", "النحل", "الإسراء", "الكهف", "مريم", "طه",
    "الأنبياء", "الحج", "المؤمنون", "النور", "الفرقان", "الشعراء",
    "النمل", "القصص", "العنكبوت", "الروم", "لقمان", "السجدة",
    "الأحزاب", "سبأ", "فاطر", "يس", "الصافات", "ص", "الزمر", "غافر",
    "فصلت", "الشورى", "الزخرف", "الدخان", "الجاثية", "الأحقاف",
    "محمد", "الفتح", "الحجرات", "ق", "الذاريات", "الطور", "النجم",
    "القمر", "الرحمن", "الواقعة", "الحديد", "المجادلة", "الحشر",
    "الممتحنة", "الصف", "الجمعة", "المنافقون", "التغابن", "الطلاق",
    "التحريم", "الملك", "القلم", "الحاقة", "المعارج", "نوح", "الجن",
    "المزمل", "المدثر", "القيامة", "الإنسان", "المرسلات", "النبأ",
    "النازعات", "عبس", "التكوير", "الانفطار", "المطففين", "الانشقاق",
    "البروج", "الطارق", "الأعلى", "الغاشية", "الفجر", "البلد",
    "الشمس", "الليل", "الضحى", "الشرح", "التين", "العلق", "القدر",
    "البينة", "الزلزلة", "العاديات", "القارعة", "التكاثر", "العصر",
    "الهمزة", "الفيل", "قريش", "الماعون", "الكوثر", "الكافرون",
    "النصر", "المسد", "الإخلاص", "الفلق", "الناس",
]

ALIASES = {
    "الانشراح": 94, "الدهر": 76, "المؤمن": 40, "بني إسرائيل": 17,
    "حم السجدة": 41, "القتال": 47, "براءة": 9, "الزلزال": 99,
    "اللهب": 111, "الم السجدة": 32,
}


def skeleton(text):
    return normalize(text, preset="aggressive")


_LOOKUP = {skeleton(name): i + 1 for i, name in enumerate(SURAHS)}
_LOOKUP.update({skeleton(name): num for name, num in ALIASES.items()})


def resolve_surah(name):
    key = skeleton(name.strip())
    # tolerate a leading "سورة" in citations (skeleton form: "سوره")
    if key.startswith("سوره "):
        key = key[len("سوره "):]
    if key in _LOOKUP:
        return _LOOKUP[key]
    # tolerate a missing/extra definite article
    alt = key[2:] if key.startswith("ال") else "ال" + key
    if alt in _LOOKUP:
        return _LOOKUP[alt]
    raise KeyError("unknown surah name: %r" % name)


BASMALA_SKEL = skeleton("بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ")


def verify(quran, surah_name, ayah_start, ayah_end, quoted_text):
    num = resolve_surah(surah_name)
    ayahs = quran[str(num)]
    if not (1 <= ayah_start <= ayah_end <= len(ayahs)):
        raise ValueError("ayah range %d-%d out of bounds for surah %d (%d ayahs)"
                         % (ayah_start, ayah_end, num, len(ayahs)))
    canonical = " ".join(ayahs[ayah_start - 1:ayah_end])
    canon_skel = skeleton(canonical)
    quote_skel = " ".join(skeleton(quoted_text).split())
    canon_cmp = " ".join(canon_skel.split())

    # Editions commonly prepend the basmala to ayah 1; quotes usually omit it.
    if ayah_start == 1 and num not in (1, 9):
        if canon_cmp.startswith(BASMALA_SKEL) and not quote_skel.startswith(BASMALA_SKEL):
            canon_cmp = canon_cmp[len(BASMALA_SKEL):].strip()

    if quote_skel == canon_cmp:
        verdict = "exact"
    elif quote_skel and quote_skel in canon_cmp:
        verdict = "partial"
    else:
        verdict = "mismatch"

    result = {
        "verdict": verdict,
        "surah_num": num,
        "ayah_start": ayah_start,
        "ayah_end": ayah_end,
        "canonical_display": canonical,
    }
    if verdict == "mismatch":
        i = next((k for k, (a, b) in enumerate(zip(quote_skel, canon_cmp))
                  if a != b), min(len(quote_skel), len(canon_cmp)))
        result["divergence"] = {
            "position": i,
            "quoted_context": quote_skel[max(0, i - 15):i + 15],
            "canonical_context": canon_cmp[max(0, i - 15):i + 15],
        }
        result.pop("canonical_display")  # do not substitute on mismatch
    return result


def parse_ayah_range(spec):
    spec = normalize(spec, preset="aggressive").replace("–", "-").replace("—", "-")
    parts = [p.strip() for p in spec.split("-") if p.strip()]
    start = int(parts[0])
    end = int(parts[1]) if len(parts) > 1 else start
    return start, end


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quran", required=True, help="quran-simple.json path")
    ap.add_argument("--surah", required=True)
    ap.add_argument("--ayah", required=True, help="e.g. 19 or 17-19 (Arabic digits OK)")
    ap.add_argument("--text", help="quoted text; stdin if omitted")
    args = ap.parse_args()

    with open(args.quran, encoding="utf-8") as fh:
        quran = json.load(fh)
    text = args.text if args.text is not None else sys.stdin.read()
    start, end = parse_ayah_range(args.ayah)
    result = verify(quran, args.surah, start, end, text)
    json.dump(result, sys.stdout, ensure_ascii=False, indent=1)
    print()
    return 0 if result["verdict"] in ("exact", "partial") else 1


if __name__ == "__main__":
    sys.exit(main())

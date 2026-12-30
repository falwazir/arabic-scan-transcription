#!/usr/bin/env python3
"""Arabic text normalization for search, indexing, matching, and deduplication.

Zero dependencies (Python 3 stdlib only). Usable as a module or CLI.

Cardinal contract: normalize identically at index time and query time.
Never normalize text destined for display.

    from normalize import normalize
    normalize("كَتَبَ")                          # standard preset -> "كتب"
    normalize(text, preset="aggressive")
    normalize(text, taa_marbuta=False)           # per-rule override
    normalize(text, dagger_alef="to_alef")       # rule mode

Rules run in a fixed order; ``fold_unicode`` (NFKC) always runs first so that
decomposed/presentation-form input flows through the later rules.
"""

import sys
import unicodedata

# ---------------------------------------------------------------------------
# Rule implementations (pure functions: str -> str)
# ---------------------------------------------------------------------------

# U+064B..U+065F: tanwin, fatha/damma/kasra, shadda, sukun, combining
# maddah/hamza (0653-0655), and the rare 0656-065F marks.
_TASHKEEL = {c: None for c in range(0x064B, 0x0660)}

# Bidi controls, zero-width chars, BOM/ZWNBSP.
_CONTROLS = {c: None for c in (
    0x200B, 0x200C, 0x200D,          # zero-width space / non-joiner / joiner
    0x200E, 0x200F,                  # LRM, RLM
    0x202A, 0x202B, 0x202C, 0x202D, 0x202E,  # bidi embedding/override
    0x2066, 0x2067, 0x2068, 0x2069,  # bidi isolates
    0xFEFF,                          # BOM / zero-width no-break space
)}

# Quranic annotation marks: sajda, waqf, small high letters, ayah signs.
_QURANIC = {c: None for c in range(0x06D6, 0x06EE)}

_ALEF_VARIANTS = {
    0x0622: 0x0627,  # آ alef madda
    0x0623: 0x0627,  # أ alef hamza above
    0x0625: 0x0627,  # إ alef hamza below
    0x0671: 0x0627,  # ٱ alef wasla
}

_DIGITS = {0x0660 + i: ord('0') + i for i in range(10)}       # ٠..٩
_DIGITS.update({0x06F0 + i: ord('0') + i for i in range(10)})  # ۰..۹


def fold_unicode(text):
    """NFKC: folds presentation forms (U+FB50-FDFF, U+FE70-FEFF),
    lam-alef ligatures (ﻻ -> لا), word ligatures (ﷲ -> الله), and
    composes decomposed hamza/madda sequences (ا+ٔ -> أ)."""
    return unicodedata.normalize("NFKC", text)


def strip_controls(text):
    """Remove bidi marks, zero-width characters, and BOM."""
    return text.translate(_CONTROLS)


def strip_tashkeel(text):
    """Remove short-vowel and related combining marks (U+064B-U+065F)."""
    return text.translate(_TASHKEEL)


def strip_dagger_alef(text, mode="strip"):
    """Handle superscript (dagger) alef U+0670.

    mode="strip"   -> remove it (default; correct for symmetric
                      index/query normalization)
    mode="to_alef" -> map to plain alef (orthographic expansion,
                      e.g. رحمٰن -> رحمان)
    """
    if mode == "to_alef":
        return text.replace("\u0670", "\u0627")
    return text.replace("\u0670", "")


def strip_tatweel(text):
    """Remove kashida/tatweel (U+0640)."""
    return text.replace("\u0640", "")


def strip_quranic_marks(text):
    """Remove Quranic annotation marks (U+06D6-U+06ED)."""
    return text.translate(_QURANIC)


def normalize_alef(text):
    """Fold alef variants: أ إ آ ٱ -> ا."""
    return text.translate(_ALEF_VARIANTS)


def normalize_alef_maqsura(text):
    """ى -> ي."""
    return text.replace("\u0649", "\u064A")


def normalize_taa_marbuta(text):
    """ة -> ه. Lossy (merges e.g. كرة/كره) but standard for search recall;
    users routinely type final ه for ة."""
    return text.replace("\u0629", "\u0647")


def fold_hamza(text):
    """ؤ -> و, ئ -> ي, standalone ء dropped. Aggressive tier only."""
    return text.translate({0x0624: 0x0648, 0x0626: 0x064A, 0x0621: None})


def normalize_digits(text):
    """Arabic-Indic ٠-٩ and Eastern ۰-۹ -> ASCII 0-9."""
    return text.translate(_DIGITS)


# ---------------------------------------------------------------------------
# Presets and orchestration
# ---------------------------------------------------------------------------

# (rule_key, function) in canonical execution order. fold_unicode is first
# by design: everything downstream assumes NFKC-composed input.
_PIPELINE = (
    ("fold_unicode", fold_unicode),
    ("controls", strip_controls),
    ("tashkeel", strip_tashkeel),
    ("dagger_alef", None),  # dispatched specially (has a mode)
    ("tatweel", strip_tatweel),
    ("quranic_marks", strip_quranic_marks),
    ("alef", normalize_alef),
    ("alef_maqsura", normalize_alef_maqsura),
    ("taa_marbuta", normalize_taa_marbuta),
    ("hamza", fold_hamza),
    ("digits", normalize_digits),
)

_LIGHT = frozenset({
    "fold_unicode", "controls", "tashkeel", "dagger_alef",
    "tatweel", "quranic_marks",
})
_STANDARD = _LIGHT | {"alef", "alef_maqsura", "taa_marbuta"}
_AGGRESSIVE = _STANDARD | {"hamza", "digits"}

PRESETS = {"light": _LIGHT, "standard": _STANDARD, "aggressive": _AGGRESSIVE}

RULE_KEYS = tuple(key for key, _ in _PIPELINE)


def normalize(text, preset="standard", dagger_alef=None, **overrides):
    """Normalize Arabic text for search/index/matching.

    Args:
        text: input string. Non-Arabic content passes through unchanged
            (aside from NFKC and control stripping, which are
            script-agnostic by design).
        preset: "light" | "standard" | "aggressive".
        dagger_alef: None (follow preset, strip mode), True/"strip",
            "to_alef", or False (disable the rule).
        **overrides: per-rule booleans to force a rule on or off
            regardless of preset. Valid keys: fold_unicode, controls,
            tashkeel, tatweel, quranic_marks, alef, alef_maqsura,
            taa_marbuta, hamza, digits.

    Returns:
        Normalized string. Idempotent for any fixed configuration.
    """
    if preset not in PRESETS:
        raise ValueError(
            "unknown preset %r (expected one of %s)"
            % (preset, ", ".join(sorted(PRESETS)))
        )
    unknown = set(overrides) - set(RULE_KEYS)
    if unknown:
        raise TypeError("unknown rule override(s): %s" % ", ".join(sorted(unknown)))

    enabled = set(PRESETS[preset])
    for key, value in overrides.items():
        (enabled.add if value else enabled.discard)(key)

    dagger_mode = "strip"
    if dagger_alef is False:
        enabled.discard("dagger_alef")
    elif dagger_alef in (None, True, "strip"):
        pass
    elif dagger_alef == "to_alef":
        dagger_mode = "to_alef"
        enabled.add("dagger_alef")
    else:
        raise ValueError("dagger_alef must be True/False/'strip'/'to_alef'")

    for key, func in _PIPELINE:
        if key not in enabled:
            continue
        if key == "dagger_alef":
            text = strip_dagger_alef(text, mode=dagger_mode)
        else:
            text = func(text)
    return text


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _build_parser():
    import argparse

    parser = argparse.ArgumentParser(
        description="Normalize Arabic text for search/indexing. "
                    "Reads stdin when no TEXT argument is given.",
    )
    parser.add_argument("text", nargs="?", help="text to normalize")
    parser.add_argument(
        "--preset", choices=sorted(PRESETS), default="standard",
        help="rule bundle (default: standard)",
    )
    parser.add_argument(
        "--dagger-alef", dest="dagger_alef_mode",
        choices=["strip", "to_alef"], default="strip",
        help="dagger alef (U+0670) handling (default: strip)",
    )
    parser.add_argument(
        "--no-dagger-alef", action="store_true",
        help="disable the dagger_alef rule",
    )
    for key in RULE_KEYS:
        if key == "dagger_alef":
            continue  # handled by the dedicated flags above
        flag = key.replace("_", "-")
        parser.add_argument(
            "--no-" + flag, dest=key, action="store_false", default=None,
            help="disable the %s rule" % key,
        )
        parser.add_argument(
            "--" + flag, dest=key, action="store_true", default=None,
            help=argparse.SUPPRESS,  # force-enable regardless of preset
        )
    return parser


def main(argv=None):
    args = _build_parser().parse_args(argv)

    overrides = {}
    dagger_alef = False if args.no_dagger_alef else args.dagger_alef_mode
    for key in RULE_KEYS:
        if key == "dagger_alef":
            continue
        value = getattr(args, key)
        if value is not None:
            overrides[key] = value

    if args.text is not None:
        source = [args.text + "\n"]
    else:
        sys.stdin.reconfigure(encoding="utf-8")
        source = sys.stdin

    sys.stdout.reconfigure(encoding="utf-8")
    for line in source:
        sys.stdout.write(
            normalize(line.rstrip("\n"), preset=args.preset,
                      dagger_alef=dagger_alef, **overrides) + "\n"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())

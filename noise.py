"""Deterministic character- and word-level noise generator (stdlib only)."""

from __future__ import annotations

import argparse
import pathlib
import random
import re
import sys

KEYBOARD_NEIGHBORS: dict[str, str] = {
    "a": "qwsz", "b": "vghn", "c": "xdfv", "d": "serfcx", "e": "wsdr",
    "f": "drtgvc", "g": "ftyhbv", "h": "gyujnb", "i": "ujko", "j": "huikmn",
    "k": "jiolm", "l": "kop", "m": "njk", "n": "bhjm", "o": "iklp",
    "p": "ol", "q": "wa", "r": "edft", "s": "awedxz", "t": "rfgy",
    "u": "yhji", "v": "cfgb", "w": "qase", "x": "zsdc", "y": "tghu",
    "z": "asx",
}

UNRELATED_WORDS: tuple[str, ...] = (
    "accordion", "albatross", "apricot", "avalanche", "bamboo", "banjo",
    "barnacle", "bicycle", "blueberry", "boulder", "cactus", "cinnamon",
    "compass", "crocodile", "cucumber", "daffodil", "dolphin", "emerald",
    "flamingo", "fountain", "gazebo", "giraffe", "glacier", "hammock",
    "hedgehog", "hurricane", "iguana", "jellyfish", "kangaroo", "lantern",
    "lobster", "marigold", "meadow", "monsoon", "mushroom", "narwhal",
    "oatmeal", "octopus", "origami", "pancake", "pelican", "penguin",
    "pineapple", "porcelain", "pretzel", "pumpkin", "raccoon", "sailboat",
    "saxophone", "seashell", "sparrow", "submarine", "sunflower", "tangerine",
    "telescope", "tornado", "umbrella", "velvet", "volcano", "walrus",
    "waterfall", "windmill", "xylophone", "zephyr",
)

WORD_TOKEN_RE = re.compile(r"([A-Za-z]+(?:'[A-Za-z]+)?)")


def _validate_level(level: float) -> None:
    if not 0.0 <= level <= 1.0:
        raise ValueError(f"Noise level must be between 0.0 and 1.0, got {level}")


def _match_case(template: str, replacement: str) -> str:
    if template.isupper() and len(template) > 1:
        return replacement.upper()
    if template[0].isupper():
        return replacement.capitalize()
    return replacement.lower()


def char_noise(text: str, level: float, seed: int) -> str:
    """Corrupt a fraction of ASCII letters via neighbor substitution, deletion, or swap."""
    _validate_level(level)
    if level == 0.0 or not text:
        return text

    rng = random.Random(seed)
    chars = list(text)
    letter_indices = [i for i, ch in enumerate(chars) if ch.isascii() and ch.isalpha()]
    count = round(len(letter_indices) * level)
    if count == 0:
        return text

    selected = set(rng.sample(letter_indices, min(count, len(letter_indices))))
    out: list[str] = []
    i = 0
    while i < len(chars):
        if i in selected:
            ch = chars[i]
            ops = ["substitute", "delete"]
            if i + 1 < len(chars) and chars[i + 1].isascii() and chars[i + 1].isalpha():
                ops.append("swap")
            op = rng.choice(ops)
            if op == "substitute":
                neighbor = rng.choice(KEYBOARD_NEIGHBORS[ch.lower()])
                out.append(neighbor.upper() if ch.isupper() else neighbor)
                i += 1
            elif op == "delete":
                i += 1
            else:
                out.append(chars[i + 1])
                out.append(ch)
                i += 2
        else:
            out.append(chars[i])
            i += 1
    return "".join(out)


def word_noise(text: str, level: float, seed: int) -> str:
    """Replace a fraction of English words with unrelated words, preserving punctuation."""
    _validate_level(level)
    if level == 0.0 or not text:
        return text

    rng = random.Random(seed)
    tokens = WORD_TOKEN_RE.split(text)
    word_positions = [idx for idx in range(1, len(tokens), 2)]
    count = round(len(word_positions) * level)
    if count == 0:
        return text

    for idx in rng.sample(word_positions, min(count, len(word_positions))):
        original = tokens[idx]
        candidate = rng.choice(UNRELATED_WORDS)
        while candidate.lower() == original.lower():
            candidate = rng.choice(UNRELATED_WORDS)
        tokens[idx] = _match_case(original, candidate)
    return "".join(tokens)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Inject deterministic char or word noise.")
    parser.add_argument("input_file", type=pathlib.Path, help="Path to UTF-8 input text file.")
    parser.add_argument("--type", dest="noise_type", choices=("char", "word"), required=True)
    parser.add_argument("--level", type=float, required=True, help="Noise fraction (e.g. 0.0, 0.2, 0.4).")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed (default: 42).")
    return parser


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    text = args.input_file.read_text(encoding="utf-8")
    fn = char_noise if args.noise_type == "char" else word_noise
    sys.stdout.write(fn(text, args.level, args.seed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

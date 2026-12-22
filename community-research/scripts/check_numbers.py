#!/usr/bin/env python3
"""List report numbers that do not appear in the raw thread texts.

Usage:
    python check_numbers.py REPORT.md DATA_DIR [--cited-only]

A line that names thread ids (bare `1abc234` or inside a reddit link) is
checked against those threads' title, full text and excerpts only. Other lines are
checked against every thread (weaker: a common number will match by chance),
skipping numbers <= 10; --cited-only skips them. Link-list lines and list
markers ("3.") are skipped.
A number matches when the source has the same value, the same value with a
k/M multiplier, or a value that rounds to it (0.884 -> 0.88).
Unmatched numbers are leads, not errors: your own measurements, counts and
model versions show up too. Check each against the source text by hand.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_corpus as bc  # noqa: E402

TID = re.compile(r"(?<![a-z0-9])(1(?=[a-z0-9]*[a-z])[a-z0-9]{6})(?![a-z0-9])")
NUM = re.compile(r"(?<![A-Za-z0-9.])(?<![A-Za-z]-)(\d[\d,]*(?:\.\d+)?)\s?([kKmM]\b|x\b|%)?(?![A-Za-z])")
STRIP = [
    re.compile(r"^\s*\d+[.)]\s"),
    re.compile(r"https?://\S+"),
    re.compile(r"\b\d{4}-\d{2}-\d{2}\b"),
    re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?\b"),
]


def numbers(text):
    """[(shown, decimals, {values})] for each number in the text."""
    for rx in STRIP:
        text = rx.sub(" ", text)
    text = TID.sub(" ", text)
    out = []
    for m in NUM.finditer(text):
        raw, suffix = m.group(1).rstrip(",").replace(",", ""), (m.group(2) or "")
        try:
            value = float(raw)
        except ValueError:
            continue
        decimals = len(raw.split(".")[1]) if "." in raw else 0
        values = {value}
        if suffix.lower() == "k":
            values.add(value * 1e3)
        elif suffix.lower() == "m":
            values.add(value * 1e6)
        out.append((m.group(0).strip(), decimals, values))
    return out


def pool(texts):
    vals = set()
    for text in texts:
        for _, _, values in numbers(text):
            vals |= values
    return vals


def matches(decimals, values, source):
    for v in values:
        for s in source:
            if abs(s - v) <= 1e-9 * max(1.0, abs(v)) or round(s, decimals) == v:
                return True
    return False


def main(report, data_dir, cited_only=False):
    full, excerpts = bc.load_data(data_dir)
    names = bc.load_titles(data_dir)
    texts = {tid: [names.get(tid, ""), full.get(tid, "")] + excerpts.get(tid, [])
             for tid in set(full) | set(excerpts) | set(names)}
    pools = {tid: pool(t) for tid, t in texts.items()}
    everything = set().union(*pools.values()) if pools else set()
    checked = unmatched = 0
    parent = []
    with open(report, encoding="utf-8") as fh:
        for no, line in enumerate(fh, 1):
            if re.match(r"\s*- (\[.*\]\()?https?://", line):
                continue
            ids = [t for t in dict.fromkeys(TID.findall(line)) if t in pools]
            if re.match(r"\s+[-*]", line):  # indented sub-bullet: inherit the parent's ids
                ids = ids or parent
            else:
                parent = ids
            if not ids and cited_only:
                continue
            source = set().union(*(pools[t] for t in ids)) if ids else everything
            for shown, decimals, values in numbers(line):
                if not ids and max(values) <= 10:
                    continue
                checked += 1
                if not matches(decimals, values, source):
                    unmatched += 1
                    where = ",".join(ids) if ids else "any thread"
                    print(f"L{no} [{where}] {shown!r} not found :: {line.strip()[:140]}")
    print(f"\nnumbers checked={checked} unmatched={unmatched}")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--cited-only"]
    if len(args) != 2:
        sys.exit(__doc__)
    main(*args, cited_only="--cited-only" in sys.argv)

#!/usr/bin/env python3
"""Flag full-read Reddit pages that may be missing the original post (OP).

Usage:
    python check_op.py DATA_DIR

Firecrawl often returns a Reddit thread's comments without the OP. For every
full page this compares the search excerpts with the page:
  TOP    an excerpt matches inside the first 80 words: the page most likely
         starts with the OP (2 misses in 97 pages measured; still skim them)
  LATER  an excerpt matches only further down: the page may open with a reply
  NONE   no excerpt is on the page, or there are no excerpts to compare
For each page it prints the title and the opening. Read the LATER/NONE
openings yourself: a reply opens with a reaction, an answer, or addresses
"OP". Label those pages full-noOP in the report. The script cannot decide
alone: a search excerpt may itself be a comment.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_corpus as bc  # noqa: E402


def classify(text, excerpts):
    words = re.findall(r"[a-z0-9']+", text.lower())
    page, top = bc.shingles(text), bc.shingles(" ".join(words[:80]))
    best_any = best_top = 0.0
    for excerpt in dict.fromkeys(excerpts or []):
        sh = bc.shingles(excerpt)
        if len(sh) < 3:
            continue
        best_any = max(best_any, len(sh & page) / len(sh))
        best_top = max(best_top, len(sh & top) / len(sh))
    if best_top > 0:
        return "TOP", best_any
    return ("LATER" if best_any >= 0.5 else "NONE"), best_any


def main(data_dir):
    full, excerpts = bc.load_data(data_dir)
    names = bc.load_titles(data_dir)
    rows = []
    for tid, text in full.items():
        status, score = classify(text, excerpts.get(tid))
        rows.append((status, tid, score, names.get(tid, "?"), text[:160]))
    order = {"NONE": 0, "LATER": 1, "TOP": 2}
    rows.sort(key=lambda r: (order[r[0]], r[1]))
    for status, tid, score, title, opening in rows:
        print(f"{status:5} {tid} match={score:.2f} | {title[:70]}\n      {opening}")
    counts = {s: sum(1 for r in rows if r[0] == s) for s in order}
    print(f"\nfull pages={len(rows)} {counts}  -> read the NONE/LATER openings, then skim TOP")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])

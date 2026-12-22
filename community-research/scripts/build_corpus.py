#!/usr/bin/env python3
"""Merge community-research round files into one analysis-ready corpus.

Usage:
    python build_corpus.py REPORT.md DATA_DIR OUT.md

REPORT.md  cumulative report; thread lines contain
           [Title](https://www.reddit.com/r/<sub>/comments/<id>/)
DATA_DIR   round JSON files in the standard shapes:
             full read : {id: {"title": str, "text": str}}   (or {id: str})
             excerpts  : [{"id": str, "txt": [str, ...]}]     (or {id: [str, ...]})
             ("excerpts": [str] and "snip": str are read as excerpts too)
Per thread it keeps the longest full text (>100 chars, not "ERR..."),
else the de-duplicated excerpts. Excerpts that do not appear in the full
text (often the original post, which Firecrawl drops on Reddit) are appended
and the thread is labelled full+excerpts. Prints counts and the output size.
"""
import glob
import json
import os
import re
import sys

LINK = re.compile(r"\[(.*)\]\((https://www\.reddit\.com/r/\w+/comments/(\w+)/?)\)")
BARE = re.compile(r"(https://www\.reddit\.com/r/\w+/comments/(\w+)/?)")


def clean(text):
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text or "")
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\u2500+ \[TRUNCATED\][\s\S]*", "", text)
    return re.sub(r"\s+", " ", text).strip()


def shingles(text, n=5):
    words = re.findall(r"[a-z0-9']+", (text or "").lower())
    return {" ".join(words[i:i + n]) for i in range(max(0, len(words) - n + 1))}


def overlap(excerpt, page_shingles):
    """Share of the excerpt's 5-word shingles found on the page (None if too short)."""
    sh = shingles(excerpt)
    return len(sh & page_shingles) / len(sh) if len(sh) >= 3 else None


def load_report(path):
    meta, section = {}, ""
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("#"):
                section = line.lstrip("# ").strip()
            m = LINK.search(line)
            if m and m.group(3) not in meta:
                meta[m.group(3)] = {"title": m.group(1), "url": m.group(2), "section": section}
            elif not m:
                b = BARE.search(line)
                if b and b.group(2) not in meta:
                    meta[b.group(2)] = {"title": b.group(2), "url": b.group(1), "section": section}
    return meta


def load_titles(data_dir):
    """{id: title} from any round file (search, selection or full-read shapes)."""
    out = {}
    for path in glob.glob(os.path.join(data_dir, "*.json")):
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            continue
        if isinstance(data, list):
            items = [(d.get("id"), d) for d in data if isinstance(d, dict)]
        elif isinstance(data, dict):
            items = list(data.items())
            for value in data.values():  # selection files: {angle: [{id, ...}]}
                if isinstance(value, list):
                    items += [(d.get("id"), d) for d in value if isinstance(d, dict)]
        else:
            continue
        for tid, value in items:
            if isinstance(tid, str) and isinstance(value, dict) and value.get("title"):
                out.setdefault(tid, value["title"])
    return out


def load_data(data_dir):
    full, excerpts = {}, {}

    def add_full(tid, text):
        text = clean(text)
        if len(text) > 100 and not text.startswith("ERR") and len(text) > len(full.get(tid, "")):
            full[tid] = text

    for path in sorted(glob.glob(os.path.join(data_dir, "*.json"))):
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            continue
        if isinstance(data, list):
            pairs = [(d.get("id"), d) for d in data if isinstance(d, dict)]
        elif isinstance(data, dict):
            pairs = list(data.items())
        else:
            continue
        for tid, value in pairs:
            if not isinstance(tid, str):
                continue
            if isinstance(value, str):
                add_full(tid, value)
            elif isinstance(value, dict):
                if isinstance(value.get("text"), str):
                    add_full(tid, value["text"])
                for key in ("txt", "excerpts"):
                    if isinstance(value.get(key), list):
                        excerpts.setdefault(tid, []).extend(x for x in value[key] if isinstance(x, str))
                if isinstance(value.get("snip"), str):
                    excerpts.setdefault(tid, []).append(value["snip"])
            elif isinstance(value, list):
                excerpts.setdefault(tid, []).extend(x for x in value if isinstance(x, str))
    return full, excerpts


def main(report, data_dir, out):
    meta = load_report(report)
    full, excerpts = load_data(data_dir)
    for tid, title in load_titles(data_dir).items():
        if tid in meta and meta[tid]["title"] == tid:
            meta[tid]["title"] = title
    counts = {"full": 0, "full+excerpts": 0, "excerpts": 0, "none": 0}
    lines = [
        "# Community research corpus",
        "",
        "Raw thread text for every link in the report. read: full = page with top comments; "
        "excerpts = search-result excerpts only. Numbers and claims are the posters' own, unverified.",
        "",
    ]
    for tid, m in meta.items():
        if tid in full:
            mode, text = "full", full[tid]
            page = shingles(text)
            missing = [clean(e) for e in dict.fromkeys(excerpts.get(tid, []))
                       if (overlap(e, page) is not None and overlap(e, page) < 0.5)]
            if missing:
                mode = "full+excerpts"
                text += " || Search excerpts not on the page: " + " || ".join(missing)
        elif excerpts.get(tid):
            mode, text = "excerpts", clean(" || ".join(dict.fromkeys(excerpts[tid])))
        else:
            mode, text = "none", "(no text captured)"
        counts[mode] += 1
        lines += [
            f"## {m['title']}",
            f"- id: {tid} | {m['url']} | section: {m['section']} | read: {mode}",
            "",
            text,
            "",
        ]
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    size = os.path.getsize(out)
    print(f"threads={len(meta)} {counts} bytes={size} ~tokens={size // 4}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])

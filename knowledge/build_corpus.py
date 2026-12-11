"""Module 2a: PDF -> page-tagged, section-aware text chunks (corpus.jsonl).
Usage: python -m knowledge.build_corpus book.pdf [out.jsonl]
Output is a LOCAL data file. Do not commit book text to a public repo (copyright)."""
import json, re, statistics, subprocess, sys
from collections import Counter
from pathlib import Path

# Chapter map from the book's contents page (printed page numbers).
CHAPTERS = [(1, "Procedure of Estimating", 1, 25), (2, "Method of Building Estimate", 26, 63),
            (3, "Estimate of Buildings", 64, 180), (4, "Roofs", 181, 212),
            (5, "R.C.C. Work and Structure", 213, 281), (6, "Sanitary and Water Supply", 282, 327),
            (7, "Road Estimating", 328, 372), (8, "Culverts, Bridges, Wells", 373, 414),
            (9, "Irrigation Works", 415, 447), (10, "Types of Estimate", 448, 471),
            (11, "Analysis of Rates", 472, 546), (12, "Quantities of Materials", 547, 562),
            (13, "Specifications", 563, 601), (14, "Rules of Measurement", 602, 620),
            (15, "Valuation", 621, 637), (16, "Technical and Design Data", 638, 678)]
MAX_CHARS = 1800


def read_pages(pdf: Path) -> list[str]:
    # -layout keeps table columns aligned, which matters for steel/weight tables
    out = subprocess.run(["pdftotext", "-layout", str(pdf), "-"],
                         capture_output=True, text=True, check=True).stdout
    return out.split("\f")


def _first_line(page: str) -> str:
    return next((l for l in page.splitlines() if l.strip()), "")


def detect_printed(pages: list[str]):
    """Printed page number from running headers; returns (per-page list, offset)."""
    found = []
    for i, p in enumerate(pages):
        l = _first_line(p)
        m = re.match(r"^\s*(\d{1,3})\s{2,}\S", l) or re.search(r"\S.*\s{2,}(\d{1,3})\s*$", l)
        found.append(int(m.group(1)) if m else None)
    diffs = [(i + 1) - n for i, n in enumerate(found) if n and i > 20]
    offset = Counter(diffs).most_common(1)[0][0]       # most common pdf-page minus printed
    return [n if n and abs((i + 1) - n - offset) <= 1 else (i + 1) - offset
            for i, n in enumerate(found)], offset


def is_heading(line: str) -> bool:
    s = line.strip()
    letters = [c for c in s if c.isalpha()]
    return (4 <= len(s) <= 60 and len(letters) >= 4 and
            sum(c.isupper() for c in letters) / len(letters) > 0.85 and
            not re.search(r"\d{3,}", s))


def chapter_of(printed: int):
    return next(((n, name) for n, name, a, b in CHAPTERS if a <= printed <= b), None)


def build(pdf: Path) -> list[dict]:
    pages = read_pages(pdf)
    printed, offset = detect_printed(pages)
    chunks, cur = [], None

    def flush():
        nonlocal cur
        if cur and len(cur["text"].strip()) > 80:
            cur["id"] = len(chunks); cur["text"] = cur["text"].strip(); chunks.append(cur)
        cur = None

    for i, page in enumerate(pages):
        ch = chapter_of(printed[i])
        if not ch:
            continue
        lines = page.splitlines()
        body = lines[lines.index(_first_line(page)) + 1:] if _first_line(page) else lines
        for line in body:
            if not line.strip():
                continue
            new_head = is_heading(line)
            if (cur is None or cur["chapter_no"] != ch[0] or new_head
                    or len(cur["text"]) > MAX_CHARS):
                heading = line.strip() if new_head else (cur["heading"] if cur and cur["chapter_no"] == ch[0] else ch[1])
                flush()
                cur = {"chapter_no": ch[0], "chapter": ch[1], "heading": heading,
                       "page_start": printed[i], "page_end": printed[i], "text": ""}
                if new_head:
                    continue
            cur["text"] += line.rstrip() + "\n"
            cur["page_end"] = printed[i]
    flush()
    print(f"pages={len(pages)} offset={offset} chunks={len(chunks)}")
    return chunks


if __name__ == "__main__":
    out = Path(sys.argv[2] if len(sys.argv) > 2 else "data/corpus.jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)
    chunks = build(Path(sys.argv[1]))
    out.write_text("\n".join(json.dumps(c, ensure_ascii=False) for c in chunks))
    for n, c in sorted(Counter(c["chapter_no"] for c in chunks).items()):
        print(f"  ch{n}: {c} chunks")
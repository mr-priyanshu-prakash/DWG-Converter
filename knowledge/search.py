"""Module 2b: keyword (BM25) search over the corpus. No embeddings or paid APIs needed.
Usage: python -m knowledge.search "deduction for openings plastering" [chapter_no]"""
import json, re, sys
from pathlib import Path
from rank_bm25 import BM25Okapi

_tok = lambda s: re.findall(r"[a-z0-9\.]+", s.lower())


class Corpus:
    def __init__(self, path="data/corpus.jsonl"):
        self.chunks = [json.loads(l) for l in Path(path).read_text().splitlines()]
        self.bm25 = BM25Okapi([_tok(c["heading"] + " " + c["text"]) for c in self.chunks])

    def search(self, query, k=5, chapters=None):
        scores = self.bm25.get_scores(_tok(query))
        ranked = sorted(range(len(scores)), key=lambda i: -scores[i])
        out = [self.chunks[i] for i in ranked
               if not chapters or self.chunks[i]["chapter_no"] in chapters]
        return out[:k]


if __name__ == "__main__":
    ch = {int(sys.argv[2])} if len(sys.argv) > 2 else None
    for c in Corpus().search(sys.argv[1], chapters=ch):
        print(f"--- ch{c['chapter_no']} p.{c['page_start']}-{c['page_end']} | {c['heading']}")
        print(c["text"][:500], "\n")
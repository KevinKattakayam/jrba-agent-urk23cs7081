"""Tokenization and document loading for policy search."""
# AI-assisted (OpenAI Codex, GPT-6): implementation in this module.

import re
import sys
from collections import Counter
from math import log
from pathlib import Path


STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "to", "of", "and", "or",
    "in", "on", "for", "my", "i", "me", "you", "your", "we", "our",
    "it", "this", "that", "do", "does", "what", "how", "can", "with",
    "be", "if", "at", "by", "from",
}


def tokenize(text):
    """Return non-stopword ASCII alphanumeric tokens in their original order."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [word for word in words if word not in STOPWORDS]


def load_chunks(docs_dir="docs"):
    """Load numbered, non-heading Markdown blocks from sorted files."""
    chunks = []
    for path in sorted(Path(docs_dir).glob("*.md")):
        text = path.read_text(encoding="utf-8")
        chunk_number = 0
        for block in re.split(r"\n\s*\n", text):
            block = block.strip()
            if not block or block.startswith("#"):
                continue
            chunk_number += 1
            chunks.append({
                "id": f"{path.name}#{chunk_number}",
                "source": path.name,
                "text": block,
            })
    return chunks


class PolicySearch:
    """Search policy chunks with BM25."""

    def __init__(self, docs_dir="docs"):
        self.chunks = load_chunks(docs_dir)
        self.term_counts = [Counter(tokenize(chunk["text"])) for chunk in self.chunks]
        self.doc_lengths = [sum(counts.values()) for counts in self.term_counts]
        self.avg_doc_length = (
            sum(self.doc_lengths) / len(self.chunks) if self.chunks else 0
        )
        self.doc_frequencies = Counter()
        for counts in self.term_counts:
            self.doc_frequencies.update(counts.keys())

    def search(self, query, k=3):
        if k <= 0 or not self.chunks:
            return []

        query_terms = dict.fromkeys(tokenize(query))
        if not query_terms:
            return []

        n = len(self.chunks)
        k1 = 1.5
        b = 0.75
        results = []
        for chunk, counts, length in zip(self.chunks, self.term_counts, self.doc_lengths):
            score = 0.0
            for term in query_terms:
                frequency = counts[term]
                if frequency == 0:
                    continue
                document_frequency = self.doc_frequencies[term]
                idf = log(
                    1 + (n - document_frequency + 0.5) / (document_frequency + 0.5)
                )
                length_factor = 1 - b + b * length / self.avg_doc_length
                score += (
                    idf * frequency * (k1 + 1) / (frequency + k1 * length_factor)
                )

            rounded_score = round(score, 3)
            if rounded_score > 0:
                results.append({**chunk, "score": rounded_score})

        results.sort(key=lambda result: (-result["score"], result["id"]))
        return results[:k]


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    question = " ".join(argv).strip()
    if not question:
        print('Usage: python rag.py "<question>"', file=sys.stderr)
        return 1

    for result in PolicySearch().search(question, k=3):
        snippet = result["text"].replace("\r", " ").replace("\n", " ")[:70]
        print(f'{result["score"]:.3f} {result["id"]} {snippet}')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

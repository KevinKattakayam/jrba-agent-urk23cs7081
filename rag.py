"""Tokenization and document loading for policy search."""

import re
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

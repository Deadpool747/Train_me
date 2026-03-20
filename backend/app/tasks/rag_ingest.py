import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class KnowledgeChunk:
    doc_id: str
    framework: str
    citation: str
    text: str
    version: str = 'v1'


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 75) -> list[str]:
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        part = words[i:i + chunk_size]
        chunks.append(' '.join(part))
        i += max(1, chunk_size - overlap)
    return chunks


def ingest_json(path: str) -> list[KnowledgeChunk]:
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    out: list[KnowledgeChunk] = []
    for doc in data:
        base = doc['content']
        for idx, ch in enumerate(chunk_text(base)):
            out.append(
                KnowledgeChunk(
                    doc_id=f"{doc['id']}_{idx}",
                    framework=doc['framework'],
                    citation=doc['citation'],
                    text=ch,
                )
            )
    return out

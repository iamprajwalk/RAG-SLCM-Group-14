"""Split passages while retaining citation locations."""
from dataclasses import dataclass
from .documents import Passage


@dataclass(frozen=True)
class Chunk:
    id: str
    text: str
    source: str
    location: str


def chunk_passages(passages: list[Passage], size: int = 180, overlap: int = 35) -> list[Chunk]:
    if size < 1 or overlap < 0 or overlap >= size:
        raise ValueError("Require size > 0 and 0 <= overlap < size")
    chunks: list[Chunk] = []
    for passage in passages:
        words = passage.text.split()
        step = size - overlap
        for start in range(0, len(words), step):
            part = words[start:start + size]
            if not part:
                break
            chunks.append(Chunk(str(len(chunks) + 1), " ".join(part),
                                passage.source, passage.location))
            if start + size >= len(words):
                break
    return chunks

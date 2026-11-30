"""Ground answers in retrieved chunks and expose their citations."""
import os
from openai import OpenAI

from .chunking import Chunk


def answer(question: str, chunks: list[Chunk]) -> dict:
    sources = [{"citation": f"[{i}]", "source": chunk.source,
                "location": chunk.location, "excerpt": chunk.text}
               for i, chunk in enumerate(chunks, 1)]
    if not chunks:
        return {"answer": "I could not find relevant information in the uploaded documents.",
                "sources": [], "mode": "no_results"}
    context = "\n\n".join(f"[{i}] {chunk.source}, {chunk.location}: {chunk.text}"
                           for i, chunk in enumerate(chunks, 1))
    model = os.getenv("RAG_LLM_MODEL")
    if not model:
        return {"answer": "Relevant passages:\n" + "\n".join(
            f"[{i}] {chunk.text}" for i, chunk in enumerate(chunks, 1)),
            "sources": sources, "mode": "retrieval_only"}
    client = OpenAI(api_key=os.getenv("RAG_LLM_API_KEY", "not-needed"),
                    base_url=os.getenv("RAG_LLM_BASE_URL") or None)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "Answer only from the supplied passages. Cite each factual claim with its passage marker such as [1]. If the passages do not answer the question, say so. Never invent citations."},
            {"role": "user", "content": f"Question: {question}\n\nPassages:\n{context}"},
        ], temperature=0)
    return {"answer": response.choices[0].message.content or "", "sources": sources,
            "mode": "generated"}

import re
from collections import Counter
from dataclasses import dataclass


@dataclass(frozen=True)
class Chunk:
    document_id: str
    filename: str
    page: int
    text: str


def split_text(text: str, chunk_size: int = 900, overlap: int = 140) -> list[str]:
    words = text.split()
    if not words:
        return []
    step = chunk_size - overlap
    return [" ".join(words[start : start + chunk_size]) for start in range(0, len(words), step)]


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def retrieve(query: str, chunks: list[Chunk], limit: int = 5) -> list[Chunk]:
    query_terms = set(tokenize(query))
    if not query_terms:
        return []

    scored: list[tuple[float, Chunk]] = []
    for chunk in chunks:
        terms = tokenize(chunk.text)
        if not terms:
            continue
        frequencies = Counter(terms)
        score = sum(
            frequencies[term] / (frequencies[term] + 0.5 + 1.5 * len(terms) / 100)
            for term in query_terms
        )
        if score:
            scored.append((score, chunk))

    scored.sort(key=lambda result: result[0], reverse=True)
    return [chunk for _, chunk in scored[:limit]]


def extractive_answer(query: str, chunks: list[Chunk]) -> str:
    if not chunks:
        return (
            "I couldn't find matching content in your uploaded documents. "
            "Upload a relevant PDF or configure a Gemini API key for general questions."
        )

    query_terms = set(tokenize(query))
    sentences = re.split(r"(?<=[.!?])\s+", " ".join(chunk.text for chunk in chunks))
    ranked = sorted(
        (
            (len(query_terms.intersection(tokenize(sentence))), sentence.strip())
            for sentence in sentences
        ),
        key=lambda result: result[0],
        reverse=True,
    )
    selected = [sentence for score, sentence in ranked[:4] if score and sentence]
    if not selected:
        selected = [chunk.text[:450].strip() for chunk in chunks[:2]]
    return "Here is the most relevant information I found in your documents:\n\n" + "\n\n".join(selected)

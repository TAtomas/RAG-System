"""Small-corpus lexical retrieval and reciprocal rank fusion."""

from collections import Counter
import math
import re


def tokenize(text: str) -> list[str]:
    return re.findall(r"[^\W_]+", text.casefold(), flags=re.UNICODE)


def bm25_rank(query: str, points: list, limit: int) -> list:
    terms = set(tokenize(query))
    if not terms or not points:
        return []
    tokens = [tokenize(point.payload.get("text", "")) for point in points]
    average_length = sum(map(len, tokens)) / len(tokens) or 1
    document_frequency = Counter(term for words in tokens for term in set(words) if term in terms)
    scored = []
    for point, words in zip(points, tokens):
        frequencies = Counter(words)
        score = 0.0
        for term in terms:
            frequency = frequencies[term]
            if not frequency:
                continue
            idf = math.log(1 + (len(points) - document_frequency[term] + .5) / (document_frequency[term] + .5))
            score += idf * frequency * 2.2 / (frequency + 1.2 * (.25 + .75 * len(words) / average_length))
        if score:
            scored.append((score, point))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [point for _, point in scored[:limit]]


def fuse_ranks(dense: list, lexical: list, limit: int, rank_constant: int = 60) -> list[tuple[float, object]]:
    scores = {}
    points = {}
    for ranking in (dense, lexical):
        for rank, point in enumerate(ranking, start=1):
            scores[point.id] = scores.get(point.id, 0.0) + 1 / (rank_constant + rank)
            points[point.id] = point
    return [(score, points[id]) for id, score in sorted(scores.items(), key=lambda item: item[1], reverse=True)[:limit]]

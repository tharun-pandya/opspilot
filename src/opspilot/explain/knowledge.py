"""Search the small factory knowledge base with TF-IDF."""

from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def load_passages(folder: str = "knowledge") -> list[dict]:
    """Split every markdown document into paragraphs."""
    root = Path(folder)
    passages = []
    for path in sorted(root.glob("*.md")):
        for paragraph in path.read_text(encoding="utf-8").split("\n\n"):
            text = paragraph.strip()
            if text:
                passages.append({"file": path.name, "text": text})
    return passages


def retrieve(question: str, top_n: int = 3, folder: str = "knowledge") -> list[dict]:
    """Return the most relevant passages for a question."""
    passages = load_passages(folder)
    if not passages:
        return []
    vectorizer = TfidfVectorizer(stop_words="english")
    matrix = vectorizer.fit_transform([item["text"] for item in passages])
    scores = cosine_similarity(vectorizer.transform([question]), matrix)[0]
    order = scores.argsort()[::-1][:top_n]
    return [
        {
            "file": passages[index]["file"],
            "text": passages[index]["text"],
            "score": round(float(scores[index]), 4),
        }
        for index in order
    ]

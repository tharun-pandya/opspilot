"""Optional answer rewriting with a language model."""

import logging
import os

logger = logging.getLogger(__name__)

RULES = (
    "Answer only from the passages below. If the answer is not there, "
    "say you do not know. Keep the answer short."
)


def rewrite(question: str, passages: list[dict]) -> str | None:
    """Return a short answer, or None when the optional model is unavailable."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None
    try:
        from google import genai
    except ImportError:
        logger.warning("GEMINI_API_KEY is set but google-genai is not installed")
        return None
    context = "\n\n".join(
        f"[{item['file']}] {item['text']}" for item in passages
    )
    prompt = f"{RULES}\n\nPassages:\n{context}\n\nQuestion: {question}"
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.0-flash", contents=prompt
        )
        return response.text
    except Exception:
        logger.warning("Language model call failed; using the best passage instead")
        return None

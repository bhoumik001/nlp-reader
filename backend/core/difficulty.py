import re
from typing import Dict
from core.tokenizer import Tokenizer


class DifficultyScorer:

    CEFR_LEVELS = [
        (0.0,  0.2,  "A1", "Beginner",     "Very simple text"),
        (0.2,  0.35, "A2", "Elementary",   "Simple sentences"),
        (0.35, 0.50, "B1", "Intermediate", "Clear standard language"),
        (0.50, 0.65, "B2", "Upper-Inter",  "Complex text"),
        (0.65, 0.80, "C1", "Advanced",     "Complex implicit meaning"),
        (0.80, 1.0,  "C2", "Mastery",      "Expert level text"),
    ]

    def __init__(self, language: str = "en"):
        self.language = language
        self.tokenizer = Tokenizer(language)

    def score(self, text: str) -> Dict:
        if not text or not text.strip():
            return self._empty_result()

        words = self.tokenizer.get_words_only(text)
        if not words:
            return self._empty_result()

        avg_word_length = sum(len(w) for w in words) / len(words)
        sentences = self._split_sentences(text)
        avg_sentence_length = len(words) / max(len(sentences), 1)

        word_score = min((avg_word_length - 3) / 7, 1.0)
        word_score = max(word_score, 0.0)

        sent_score = min((avg_sentence_length - 5) / 25, 1.0)
        sent_score = max(sent_score, 0.0)

        final_score = round((word_score * 0.6) + (sent_score * 0.4), 3)

        cefr_level, cefr_name, cefr_desc = self._get_cefr(final_score)

        return {
            "cefr_level": cefr_level,
            "cefr_name": cefr_name,
            "cefr_description": cefr_desc,
            "difficulty_score": final_score,
            "stats": {
                "total_words": len(words),
                "total_sentences": len(sentences),
                "avg_word_length": round(avg_word_length, 2),
                "avg_sentence_length": round(avg_sentence_length, 2),
            },
            "language": self.language,
        }

    def _get_cefr(self, score: float):
        for low, high, level, name, desc in self.CEFR_LEVELS:
            if low <= score < high:
                return level, name, desc
        return "C2", "Mastery", "Expert level text"

    def _split_sentences(self, text: str) -> list:
        sentences = re.split(r"[.!?।۔。]+", text)
        return [s.strip() for s in sentences if s.strip()]

    def _empty_result(self) -> Dict:
        return {
            "cefr_level": "A1",
            "cefr_name": "Beginner",
            "cefr_description": "No text provided",
            "difficulty_score": 0.0,
            "stats": {
                "total_words": 0,
                "total_sentences": 0,
                "avg_word_length": 0.0,
                "avg_sentence_length": 0.0,
            },
            "language": self.language,
        }
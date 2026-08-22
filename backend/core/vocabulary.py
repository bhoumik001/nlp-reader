from typing import List, Dict
from collections import Counter
from core.tokenizer import Tokenizer


class VocabularyBuilder:

    def __init__(self, language: str = "en"):
        self.language = language
        self.tokenizer = Tokenizer(language)

    def analyze(self, text: str) -> Dict:
        words = self.tokenizer.get_words_only(text)

        if not words:
            return self._empty_result()

        words_lower = [w.lower() for w in words]
        frequency = Counter(words_lower)
        unique_words = list(frequency.keys())
        richness = round(len(unique_words) / len(words), 2)

        most_common = frequency.most_common(5)
        least_common = frequency.most_common()[:-6:-1]

        return {
            "total_words": len(words),
            "unique_word_count": len(unique_words),
            "unique_words": unique_words,
            "vocabulary_richness": richness,
            "frequency": dict(frequency),
            "most_common": [
                {"word": w, "count": c} for w, c in most_common
            ],
            "least_common": [
                {"word": w, "count": c} for w, c in least_common
            ],
            "language": self.language,
        }

    def get_unique_words(self, text: str) -> List[str]:
        words = self.tokenizer.get_words_only(text)
        return sorted(set(w.lower() for w in words))

    def _empty_result(self) -> Dict:
        return {
            "total_words": 0,
            "unique_word_count": 0,
            "unique_words": [],
            "vocabulary_richness": 0.0,
            "frequency": {},
            "most_common": [],
            "least_common": [],
            "language": self.language,
        }
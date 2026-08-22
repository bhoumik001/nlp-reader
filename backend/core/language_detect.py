from config import settings

LANGUAGE_PATTERNS = {
    "zh": (0x4E00, 0x9FFF),
    "ja": (0x3040, 0x30FF),
    "ru": (0x0400, 0x04FF),
    "hi": (0x0900, 0x097F),
}


class LanguageDetector:

    def __init__(self):
        self.supported = settings.SUPPORTED_LANGUAGES

    def detect(self, text: str) -> str:
        if not text or not text.strip():
            return "en"

        text = text.strip()
        scores = {lang: 0 for lang in LANGUAGE_PATTERNS}

        for char in text:
            code = ord(char)
            for lang, (start, end) in LANGUAGE_PATTERNS.items():
                if start <= code <= end:
                    scores[lang] += 1

        best_lang = max(scores, key=scores.get)

        if scores[best_lang] == 0:
            return "en"

        return best_lang

    def is_supported(self, language: str) -> bool:
        return language in self.supported

    def get_language_name(self, code: str) -> str:
        names = {
            "en": "English",
            "hi": "Hindi",
            "zh": "Chinese",
            "ja": "Japanese",
            "ru": "Russian",
        }
        return names.get(code, "Unknown")


language_detector = LanguageDetector()
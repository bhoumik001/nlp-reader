import re
from typing import List
from dataclasses import dataclass


@dataclass
class Token:
    text: str
    position: int
    start: int
    end: int
    token_type: str


class Tokenizer:

    PATTERNS = {
        "number":      r"\d+\.?\d*",
        "punctuation": r"[^\w\s]",
        "word":        r"\w+",
    }

    def __init__(self, language: str = "en"):
        self.language = language

    def tokenize(self, text: str) -> List[Token]:
        if not text or not text.strip():
            return []

        if self.language in ("zh", "ja"):
            return self._tokenize_cjk(text)

        return self._tokenize_standard(text)

    def _tokenize_standard(self, text: str) -> List[Token]:
        tokens = []
        position = 0

        combined = "|".join(
            f"(?P<{name}>{pattern})"
            for name, pattern in self.PATTERNS.items()
        )

        for match in re.finditer(combined, text, re.UNICODE):
            token_type = match.lastgroup or "word"
            tokens.append(Token(
                text=match.group(),
                position=position,
                start=match.start(),
                end=match.end(),
                token_type=token_type,
            ))
            position += 1

        return tokens

    def _tokenize_cjk(self, text: str) -> List[Token]:
        tokens = []
        position = 0

        for i, char in enumerate(text):
            if char.strip():
                token_type = "punctuation" if not char.isalnum() else "word"
                tokens.append(Token(
                    text=char,
                    position=position,
                    start=i,
                    end=i + 1,
                    token_type=token_type,
                ))
                position += 1

        return tokens

    def get_words_only(self, text: str) -> List[str]:
        tokens = self.tokenize(text)
        return [t.text for t in tokens if t.token_type == "word"]

    def to_dict(self, tokens: List[Token]) -> List[dict]:
        return [
            {
                "text": t.text,
                "position": t.position,
                "start": t.start,
                "end": t.end,
                "type": t.token_type,
            }
            for t in tokens
        ]
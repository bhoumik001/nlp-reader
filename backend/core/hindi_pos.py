"""
Module: Hindi POS Tagger (File Based)
Description: TXT files se words load karta hai
             Server start pe ek baar load — fast!
Version: 2.0
"""

import os
import re
from typing import Dict


POS_COLORS = {
    "Noun":        "#FFD700",
    "Pronoun":     "#FCA5A5",
    "Verb":        "#60A5FA",
    "Adjective":   "#86EFAC",
    "Adverb":      "#D8B4FE",
    "Conjunction": "#6EE7B7",
    "Preposition": "#FCD34D",
    "Punctuation": "#9CA3AF",
}

HINDI_TENSE = {
    "था": "Past Tense",
    "थी": "Past Tense",
    "थे": "Past Tense",
    "है": "Present Tense",
    "हैं": "Present Tense",
    "हूँ": "Present Tense",
    "होगा": "Future Tense",
    "होगी": "Future Tense",
    "होंगे": "Future Tense",
    "जाएगा": "Future Tense",
    "रहा": "Present Continuous",
    "रही": "Present Continuous",
    "रहे": "Present Continuous",
    "गया": "Past Tense",
    "गई": "Past Tense",
    "जाता": "Present Tense",
    "जाती": "Present Tense",
}

DATA_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "data", "hindi"
)


def load_words(filename: str) -> set:
    filepath = os.path.join(DATA_PATH, filename)
    words = set()
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                word = line.strip()
                if word:
                    words.add(word)
        print(f"✅ Loaded {len(words)} words from {filename}")
    except FileNotFoundError:
        print(f"⚠️ File not found: {filename}")
    return words


class HindiPOSTagger:

    def __init__(self):
        print("Loading Hindi POS Tagger...")
        self.nouns        = load_words("nouns.txt")
        self.verbs        = load_words("verbs.txt")
        self.adjectives   = load_words("adjectives.txt")
        self.adverbs      = load_words("adverbs.txt")
        self.pronouns     = load_words("pronouns.txt")
        self.conjunctions = load_words("conjunctions.txt")
        self.prepositions = load_words("prepositions.txt")
        print(f"✅ Hindi POS Tagger ready!")
        print(f"   Total words loaded: {self._total_words()}")

    def _total_words(self) -> int:
        return (
            len(self.nouns) +
            len(self.verbs) +
            len(self.adjectives) +
            len(self.adverbs) +
            len(self.pronouns) +
            len(self.conjunctions) +
            len(self.prepositions)
        )

    def tag(self, text: str) -> Dict:
        if not text or not text.strip():
            return self._empty_result()

        sentences_text = re.split(r'[।!?]+', text)
        sentences_text = [s.strip() for s in sentences_text if s.strip()]

        sentences = []
        sentence_tenses = {}

        for sent in sentences_text:
            tense = self._detect_tense(sent)
            sentences.append({
                "text": sent,
                "tense": tense,
            })
            for word in sent.split():
                clean_word = word.strip('।,!?.')
                sentence_tenses[clean_word] = tense

        words = []
        all_tokens = text.split()

        for token in all_tokens:
            clean = token.strip('।,!?.')
            pos, color = self._get_pos(clean)
            tense = sentence_tenses.get(clean, "Unknown")

            words.append({
                "text": token,
                "pos": pos,
                "label": pos,
                "color": color,
                "is_space": False,
                "tense": tense,
            })

        pos_counts = {}
        for word in words:
            label = word["label"]
            pos_counts[label] = pos_counts.get(label, 0) + 1

        return {
            "words": words,
            "sentences": sentences,
            "pos_counts": pos_counts,
            "total_words": len(words),
        }

    def _get_pos(self, word: str):
        if word in self.pronouns:
            return "Pronoun",     POS_COLORS["Pronoun"]
        elif word in self.verbs:
            return "Verb",        POS_COLORS["Verb"]
        elif word in self.adjectives:
            return "Adjective",   POS_COLORS["Adjective"]
        elif word in self.adverbs:
            return "Adverb",      POS_COLORS["Adverb"]
        elif word in self.conjunctions:
            return "Conjunction", POS_COLORS["Conjunction"]
        elif word in self.prepositions:
            return "Preposition", POS_COLORS["Preposition"]
        elif word in self.nouns:
            return "Noun",        POS_COLORS["Noun"]
        elif word in ['।', ',', '!', '?', '.']:
            return "Punctuation", POS_COLORS["Punctuation"]
        else:
            return "Noun",        POS_COLORS["Noun"]

    def _detect_tense(self, sentence: str) -> str:
        for word, tense in HINDI_TENSE.items():
            if word in sentence:
                return tense
        return "Unknown"

    def reload(self):
        print("Reloading Hindi words...")
        self.__init__()

    def _empty_result(self) -> Dict:
        return {
            "words": [],
            "sentences": [],
            "pos_counts": {},
            "total_words": 0,
        }


hindi_pos_tagger = HindiPOSTagger()
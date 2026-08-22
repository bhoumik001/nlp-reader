"""
Module 08: POS Tagger
Description: Multiple language support
Version: 2.0
"""

import spacy
from typing import Dict


POS_COLORS = {
    "NOUN":    {"color": "#FFD700", "label": "Noun"},
    "PROPN":   {"color": "#FFA500", "label": "Proper Noun"},
    "VERB":    {"color": "#60A5FA", "label": "Verb"},
    "AUX":     {"color": "#93C5FD", "label": "Auxiliary Verb"},
    "ADJ":     {"color": "#86EFAC", "label": "Adjective"},
    "ADV":     {"color": "#D8B4FE", "label": "Adverb"},
    "PRON":    {"color": "#FCA5A5", "label": "Pronoun"},
    "DET":     {"color": "#E5E7EB", "label": "Determiner"},
    "ADP":     {"color": "#FCD34D", "label": "Preposition"},
    "CCONJ":   {"color": "#6EE7B7", "label": "Conjunction"},
    "PUNCT":   {"color": "#9CA3AF", "label": "Punctuation"},
    "NUM":     {"color": "#F9A8D4", "label": "Number"},
}

TENSE_PATTERNS = {
    "VBD": "Past Tense",
    "VBZ": "Present Tense (3rd person)",
    "VBP": "Present Tense",
    "VBG": "Present Continuous",
    "VBN": "Past Participle",
    "VB":  "Base Form",
    "MD":  "Modal Verb",
}


class POSTagger:

    def __init__(self):
        print("Loading POS Tagger models...")
        self.models = {}

        try:
            self.models["en"] = spacy.load("en_core_web_sm")
            print("✅ English model loaded!")
        except Exception as e:
            print(f"⚠️ English model error: {e}")

        try:
            self.models["ja"] = spacy.load("ja_core_news_sm")
            print("✅ Japanese model loaded!")
        except Exception as e:
            print(f"⚠️ Japanese model error: {e}")

        try:
            self.models["ru"] = spacy.load("ru_core_news_sm")
            print("✅ Russian model loaded!")
        except Exception as e:
            print(f"⚠️ Russian model error: {e}")

        print("POS Tagger ready!")

    def tag(self, text: str, language: str = "en") -> Dict:
        if not text or not text.strip():
            return self._empty_result()

        nlp = self.models.get(language) or self.models.get("en")
        doc = nlp(text[:5000])

        words = []
        for token in doc:
            pos = token.pos_
            color_info = POS_COLORS.get(pos, {"color": "#FFFFFF", "label": pos})
            words.append({
                "text": token.text,
                "pos": pos,
                "label": color_info["label"],
                "color": color_info["color"],
                "is_space": token.is_space,
            })

        sentences = []
        for sent in doc.sents:
            tense = self._detect_tense(sent)
            sentences.append({
                "text": sent.text,
                "tense": tense,
                "start": sent.start,
                "end": sent.end,
            })

        pos_counts = {}
        for word in words:
            label = word["label"]
            pos_counts[label] = pos_counts.get(label, 0) + 1

        return {
            "words": words,
            "sentences": sentences,
            "pos_counts": pos_counts,
            "total_words": len([w for w in words if not w["is_space"]]),
        }

    def _detect_tense(self, sent) -> str:
        for token in sent:
            tag = token.tag_
            morph = str(token.morph)

            # English tense
            if tag in TENSE_PATTERNS:
                return TENSE_PATTERNS[tag]

            # Russian tense
            if "Tense=Past" in morph:
                return "Past Tense"
            if "Tense=Pres" in morph:
                return "Present Tense"
            if "Tense=Fut" in morph:
                return "Future Tense"
            if "Aspect=Imp" in morph:
                return "Imperfective"

            # Japanese tense
            sent_text = sent.text
            if "ました" in sent_text or "だった" in sent_text or "でした" in sent_text:
                return "Past Tense"
            if "ます" in sent_text or "います" in sent_text or "である" in sent_text:
                return "Present Tense"
            if "ましょう" in sent_text or "でしょう" in sent_text or "つもり" in sent_text:
                return "Future/Volitional"

    def _empty_result(self) -> Dict:
        return {
            "words": [],
            "sentences": [],
            "pos_counts": {},
            "total_words": 0,
        }


pos_tagger = POSTagger()
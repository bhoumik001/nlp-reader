"""
Module 06: Pronunciation Guide
Description: Word ki pronunciation IPA mein deta hai
Supported: English
Version: 1.0
"""

import pronouncing
from typing import Dict, List


class PronunciationGuide:
    """
    CMU Pronouncing Dictionary use karta hai.
    Free, offline, lightweight!
    """

    def get(self, word: str) -> Dict:
        """
        Word ki pronunciation info return karta hai.

        Args:
            word: English word

        Returns:
            Dict with phones, syllables, stress
        """
        word = word.lower().strip()

        if not word:
            return self._empty_result(word)

        phones_list = pronouncing.phones_for_word(word)

        if not phones_list:
            return self._empty_result(word)

        phones = phones_list[0]

        syllable_count = pronouncing.syllable_count(phones)
        stresses = pronouncing.stresses(phones)

        # Phones ko readable format mein convert karo
        phone_list = phones.split()

        return {
            "word": word,
            "found": True,
            "phones": phones,
            "phone_list": phone_list,
            "syllable_count": syllable_count,
            "stress_pattern": stresses,
            "rhymes": pronouncing.rhymes(word)[:5],
        }

    def _empty_result(self, word: str) -> Dict:
        """Word nahi mila."""
        return {
            "word": word,
            "found": False,
            "phones": "",
            "phone_list": [],
            "syllable_count": 0,
            "stress_pattern": "",
            "rhymes": [],
        }


# Global instance
pronunciation_guide = PronunciationGuide()
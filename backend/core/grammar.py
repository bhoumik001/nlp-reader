"""
Module 05: Grammar Checker
Description: Text ki grammar mistakes detect karta hai
Supported: English (Phase 1)
Version: 1.0
"""

import language_tool_python
from typing import List, Dict


class GrammarChecker:
    """
    Grammar checker — LanguageTool use karta hai.
    Free, offline, open source!
    """

    def __init__(self):
        """Initialize LanguageTool."""
        print("Loading Grammar Checker... (first time thoda time lagega)")
        self.tool = language_tool_python.LanguageTool('en-US')
        print("Grammar Checker ready!")

    def check(self, text: str) -> Dict:
        """
        Text ki grammar check karta hai.

        Args:
            text: Input text

        Returns:
            Dict with errors, suggestions, corrected text
        """
        if not text or not text.strip():
            return self._empty_result()

        matches = self.tool.check(text)

        errors = []
        for match in matches:
            errors.append({
                "message": match.message,
                "offset": match.offset,
                "length": match.error_length,
                "bad_text": text[match.offset:match.offset + match.error_length],
                "suggestions": match.replacements[:3],
                "rule_id": match.rule_id,
                "category": match.category,
            })

        corrected = language_tool_python.utils.correct(text, matches)

        return {
            "original_text": text,
            "corrected_text": corrected,
            "error_count": len(errors),
            "errors": errors,
            "is_correct": len(errors) == 0,
        }

    def _empty_result(self) -> Dict:
        """Empty result."""
        return {
            "original_text": "",
            "corrected_text": "",
            "error_count": 0,
            "errors": [],
            "is_correct": True,
        }


# Global instance
grammar_checker = GrammarChecker()
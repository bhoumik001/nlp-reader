"""
Module 07: PDF Reader
Description: PDF file se text extract karta hai
Version: 2.0
"""

import base64
import binascii
import io
from typing import Dict

import PyPDF2


MAX_PDF_SIZE = 20 * 1024 * 1024  # 20 MB


class PDFReader:
    """
    PDF file se text extract karta hai.

    PyPDF2 use karta hai.
    """

    def extract(self, pdf_base64: str) -> Dict:
        """
        Base64 encoded PDF se text extract karta hai.

        Args:
            pdf_base64: Base64 encoded PDF data.

        Returns:
            Dict containing extracted PDF information.
        """

        if not pdf_base64 or not pdf_base64.strip():
            return self._error_result(
                "PDF data is empty."
            )

        pdf_base64 = pdf_base64.strip()

        # Approximate Base64 size check.
        max_base64_size = (
            MAX_PDF_SIZE * 4 // 3
        ) + 1024

        if len(pdf_base64) > max_base64_size:
            return self._error_result(
                "PDF is too large. Maximum size is 20 MB."
            )

        try:
            pdf_data = base64.b64decode(
                pdf_base64,
                validate=True,
            )
        except (binascii.Error, ValueError):
            return self._error_result(
                "Invalid Base64 PDF data."
            )

        if not pdf_data:
            return self._error_result(
                "PDF data is empty."
            )

        if len(pdf_data) > MAX_PDF_SIZE:
            return self._error_result(
                "PDF is too large. Maximum size is 20 MB."
            )

        # Verify PDF file signature.
        if not pdf_data.startswith(b"%PDF-"):
            return self._error_result(
                "Invalid PDF file."
            )

        try:
            pdf_file = io.BytesIO(pdf_data)

            reader = PyPDF2.PdfReader(pdf_file)

            if reader.is_encrypted:
                try:
                    decrypt_result = reader.decrypt("")
                except Exception:
                    decrypt_result = 0

                if not decrypt_result:
                    return self._error_result(
                        "Encrypted PDFs are not supported."
                    )

            total_text = ""
            pages = []

            for index, page in enumerate(reader.pages):
                try:
                    page_text = page.extract_text() or ""
                except Exception:
                    page_text = ""

                page_text = page_text.strip()

                pages.append(
                    {
                        "page": index + 1,
                        "text": page_text,
                        "word_count": len(
                            page_text.split()
                        ),
                    }
                )

                if page_text:
                    total_text += page_text + "\n"

            total_text = total_text.strip()

            word_count = len(
                total_text.split()
            )

            return {
                "success": True,
                "total_pages": len(reader.pages),
                "total_text": total_text,
                "word_count": word_count,
                "pages": pages,
                "preview": (
                    total_text[:500] + "..."
                    if len(total_text) > 500
                    else total_text
                ),
                "has_text": bool(total_text),
            }

        except PyPDF2.errors.PdfReadError:
            return self._error_result(
                "Unable to read the PDF. "
                "The file may be corrupted or invalid."
            )

        except Exception:
            return self._error_result(
                "PDF processing failed."
            )

    @staticmethod
    def _error_result(message: str) -> Dict:
        """
        Standard error response.
        """

        return {
            "success": False,
            "error": message,
            "total_pages": 0,
            "total_text": "",
            "word_count": 0,
            "pages": [],
            "preview": "",
            "has_text": False,
        }


# Global instance
pdf_reader = PDFReader()
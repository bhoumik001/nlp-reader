"""
Routes: Vocabulary
Description: Vocabulary analysis endpoint
Version: 1.0
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from database.connection import get_db
from models.user import User
from api.routes.analyze import get_current_user
from core.language_detect import language_detector
from core.vocabulary import VocabularyBuilder


router = APIRouter(
    prefix="/vocabulary",
    tags=["Vocabulary"],
)


class VocabularyRequest(BaseModel):
    text: str
    language: Optional[str] = None


class VocabularyResponse(BaseModel):
    success: bool
    data: dict = {}
    error: Optional[str] = None


@router.post(
    "/analyze",
    response_model=VocabularyResponse,
)
async def analyze_vocabulary(
    request: VocabularyRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Text ka vocabulary analysis karta hai.

    Auth:
        Bearer token required

    Returns:
        Total words
        Unique words
        Vocabulary richness
        Word frequency
        Most common words
        Least common words
    """

    text = request.text.strip()

    if not text:
        raise HTTPException(
            status_code=400,
            detail="Text cannot be empty",
        )

    if len(text) > 10000:
        raise HTTPException(
            status_code=400,
            detail="Text too long. Max 10000 characters.",
        )

    # Language detect karo
    if request.language:
        language = request.language.lower().strip()

        if not language_detector.is_supported(language):
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported language: {language}",
            )
    else:
        language = language_detector.detect(text)

    # Vocabulary analyzer
    vocabulary_builder = VocabularyBuilder(language)

    result = vocabulary_builder.analyze(text)

    return VocabularyResponse(
        success=True,
        data={
            "language": {
                "code": language,
                "name": language_detector.get_language_name(language),
            },
            **result,
        },
    )
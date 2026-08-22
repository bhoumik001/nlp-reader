"""
Routes: Pronunciation
Description: Word pronunciation endpoint
Version: 1.0
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional

from database.connection import get_db
from models.user import User
from api.routes.analyze import get_current_user
from core.pronunciation import pronunciation_guide

router = APIRouter(prefix="/pronunciation", tags=["Pronunciation"])


class PronunciationRequest(BaseModel):
    word: str


class PronunciationResponse(BaseModel):
    success: bool
    data: dict = {}
    error: Optional[str] = None


@router.post("/get", response_model=PronunciationResponse)
async def get_pronunciation(
    request: PronunciationRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Word ki pronunciation return karta hai.
    Auth: Bearer token required
    """
    word = request.word.strip()

    if not word:
        raise HTTPException(
            status_code=400,
            detail="Word cannot be empty"
        )

    result = pronunciation_guide.get(word)

    return PronunciationResponse(
        success=True,
        data=result
    )
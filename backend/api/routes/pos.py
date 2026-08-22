"""
Routes: POS Tagger
Description: Part of Speech tagging endpoint
Version: 2.0
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional

from database.connection import get_db
from models.user import User
from api.routes.analyze import get_current_user
from core.pos_tagger import pos_tagger
from core.hindi_pos import hindi_pos_tagger
from core.language_detect import language_detector

router = APIRouter(prefix="/pos", tags=["POS Tagger"])


class POSRequest(BaseModel):
    text: str


class POSResponse(BaseModel):
    success: bool
    data: dict = {}
    error: Optional[str] = None


@router.post("/tag", response_model=POSResponse)
async def tag_text(
    request: POSRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Text ka POS tagging karta hai.
    Hindi → Hindi POS Tagger
    Baaki → spaCy English Tagger
    Auth: Bearer token required
    """
    text = request.text.strip()

    if not text:
        raise HTTPException(
            status_code=400,
            detail="Text cannot be empty"
        )

    # Language detect karo
    language = language_detector.detect(text)

    # Language ke hisaab se tagger choose karo
    if language == "hi":
        result = hindi_pos_tagger.tag(text)
    else:
        result = pos_tagger.tag(text, language)

    return POSResponse(
        success=True,
        data=result
    )
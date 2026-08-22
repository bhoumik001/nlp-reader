from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional
from pydantic import BaseModel
from datetime import datetime, timedelta

from database.connection import get_db
from models.user import User, UsageLog
from core.auth import decode_token
from core.language_detect import language_detector
from core.tokenizer import Tokenizer
from core.vocabulary import VocabularyBuilder
from core.difficulty import DifficultyScorer
from config import settings

router = APIRouter(prefix="/analyze", tags=["NLP Analysis"])
security = HTTPBearer()


class AnalyzeRequest(BaseModel):
    text: str
    language: Optional[str] = None


class AnalyzeResponse(BaseModel):
    success: bool
    data: dict = {}
    error: Optional[str] = None
    version: str = "1.0"


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    token = credentials.credentials

    payload = decode_token(token)

    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload.get("sub")

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    result = await db.execute(
        select(User).where(User.id == user_id)
    )

    user = result.scalar_one_or_none()

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


async def check_rate_limit(user: User, db: AsyncSession) -> None:
    limit = (
        settings.FREE_REQUESTS_PER_HOUR
        if user.plan == "free"
        else settings.PAID_REQUESTS_PER_HOUR
    )

    one_hour_ago = datetime.utcnow() - timedelta(hours=1)

    result = await db.execute(
        select(func.count(UsageLog.id)).where(
            UsageLog.user_id == user.id,
            UsageLog.created_at >= one_hour_ago,
        )
    )
    count = result.scalar()

    if count >= limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded. Limit: {limit}/hour."
        )


@router.post("", response_model=AnalyzeResponse)
async def analyze_text(
    request: AnalyzeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    text = request.text.strip()

    if not text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Text cannot be empty"
        )

    if len(text) > settings.MAX_TEXT_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Text too long. Max {settings.MAX_TEXT_LENGTH} chars."
        )

    await check_rate_limit(current_user, db)

    if request.language:
        if not language_detector.is_supported(request.language):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported language.",
            )

        language = request.language
    else:
        language = language_detector.detect(text)

    tokenizer = Tokenizer(language)
    vocab_builder = VocabularyBuilder(language)
    difficulty_scorer = DifficultyScorer(language)

    tokens = tokenizer.to_dict(tokenizer.tokenize(text))
    vocabulary = vocab_builder.analyze(text)
    difficulty = difficulty_scorer.score(text)

    usage = UsageLog(
        user_id=current_user.id,
        language=language,
        char_count=len(text),
    )
    db.add(usage)

    await db.commit()

    return AnalyzeResponse(
        success=True,
        data={
            "language": {
                "code": language,
                "name": language_detector.get_language_name(language),
            },
            "tokens": tokens,
            "vocabulary": vocabulary,
            "difficulty": difficulty,
        }
    )
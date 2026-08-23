"""
Routes: Grammar
Description: Grammar checking endpoint
Version: 2.0
"""

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from starlette.concurrency import run_in_threadpool

from sqlalchemy.ext.asyncio import AsyncSession

from pydantic import (
    BaseModel,
    Field,
)

from typing import Optional

from database.connection import get_db
from models.user import User

from api.routes.analyze import get_current_user

from core.grammar import grammar_checker


router = APIRouter(
    prefix="/grammar",
    tags=["Grammar"],
)


# ============================================================
# REQUEST
# ============================================================

class GrammarRequest(BaseModel):

    text: str = Field(
        ...,
        min_length=1,
        max_length=5000,
    )


# ============================================================
# RESPONSE
# ============================================================

class GrammarResponse(BaseModel):

    success: bool

    data: dict = {}

    error: Optional[str] = None


# ============================================================
# CHECK GRAMMAR
# ============================================================

@router.post(
    "/check",
    response_model=GrammarResponse,
)
async def check_grammar(
    request: GrammarRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Check grammar using LanguageTool.

    Authentication:
        Bearer JWT required.

    Supported language:
        English (en-US)

    Maximum text:
        5000 characters.
    """

    # --------------------------------------------------------
    # Clean input
    # --------------------------------------------------------

    text = request.text.strip()

    if not text:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Text cannot be empty.",
        )

    # --------------------------------------------------------
    # Explicit length check
    # --------------------------------------------------------

    if len(text) > 5000:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Text too long. "
                "Maximum 5000 characters."
            ),
        )

    # --------------------------------------------------------
    # Grammar check
    # --------------------------------------------------------

    try:

        result = await run_in_threadpool(
            grammar_checker.check,
            text,
        )
    except Exception:

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "Grammar checker is temporarily "
                "unavailable."
            ),
        )

    # --------------------------------------------------------
    # Success
    # --------------------------------------------------------

    return GrammarResponse(
        success=True,
        data=result,
        error=None,
    )
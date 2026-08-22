"""
Routes: User
Description: User profile and usage information
Version: 2.0
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel, Field

from database.connection import get_db
from models.user import User, UsageLog
from api.routes.analyze import get_current_user


router = APIRouter(
    prefix="/user",
    tags=["User"],
)


class ProfileResponse(BaseModel):
    success: bool
    data: dict = Field(default_factory=dict)


@router.get(
    "/profile",
    response_model=ProfileResponse,
)
async def get_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Return the authenticated user's profile and usage count.
    """

    result = await db.execute(
        select(func.count(UsageLog.id))
        .where(
            UsageLog.user_id == current_user.id
        )
    )

    total_requests = result.scalar() or 0

    return ProfileResponse(
        success=True,
        data={
            "user_id": current_user.id,
            "email": current_user.email,
            "full_name": current_user.full_name,
            "plan": current_user.plan,
            "member_since": current_user.created_at.isoformat(),
            "total_requests": total_requests,
        },
    )


@router.get(
    "/usage",
    response_model=ProfileResponse,
)
async def get_usage(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Return usage statistics for the authenticated user.
    """

    result = await db.execute(
        select(
            UsageLog.language,
            func.count(UsageLog.id).label("count"),
            func.sum(UsageLog.char_count).label("total_chars"),
        )
        .where(
            UsageLog.user_id == current_user.id
        )
        .group_by(
            UsageLog.language
        )
    )

    language_stats = [
        {
            "language": row.language,
            "requests": row.count,
            "total_characters": row.total_chars or 0,
        }
        for row in result.fetchall()
    ]

    return ProfileResponse(
        success=True,
        data={
            "plan": current_user.plan,
            "language_breakdown": language_stats,
        },
    )
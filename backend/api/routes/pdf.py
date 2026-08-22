"""
Routes: PDF
Description: PDF upload aur text extract endpoint
Version: 1.0
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional

from database.connection import get_db
from models.user import User
from api.routes.analyze import get_current_user
from core.pdf_reader import pdf_reader

router = APIRouter(prefix="/pdf", tags=["PDF"])


class PDFRequest(BaseModel):
    pdf_base64: str


class PDFResponse(BaseModel):
    success: bool
    data: dict = {}
    error: Optional[str] = None


@router.post("/extract", response_model=PDFResponse)
async def extract_pdf(
    request: PDFRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    PDF se text extract karta hai.
    Auth: Bearer token required
    """
    if not request.pdf_base64:
        raise HTTPException(
            status_code=400,
            detail="PDF data missing"
        )

    result = pdf_reader.extract(request.pdf_base64)

    if not result["success"]:
        raise HTTPException(
            status_code=400,
            detail=result.get("error", "PDF processing failed")
        )

    return PDFResponse(
        success=True,
        data=result
    )
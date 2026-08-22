"""
Routes: Image
Description: Image to novel scene using Groq Vision
Version: 3.0
"""

import base64
import binascii
import logging
import re
from typing import Optional

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from groq import Groq

from pydantic import (
    BaseModel,
    Field,
    field_validator,
    model_validator,
)

from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from database.connection import get_db
from models.user import User
from api.routes.analyze import get_current_user
from core.rate_limit import image_rate_limiter


# ============================================================
# ROUTER
# ============================================================

router = APIRouter(
    prefix="/image",
    tags=["Image"],
)


# ============================================================
# LOGGER
# ============================================================

logger = logging.getLogger(__name__)


# ============================================================
# GROQ CLIENT
# ============================================================

if not settings.GROQ_API_KEY:
    raise RuntimeError(
        "GROQ_API_KEY is not configured."
    )


client = Groq(
    api_key=settings.GROQ_API_KEY,
)


# ============================================================
# IMAGE CONFIGURATION
# ============================================================

ALLOWED_MIME_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
}

MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10 MB


# ============================================================
# IMAGE SIGNATURE VALIDATION
# ============================================================

def validate_image_signature(
    image_data: bytes,
    mime_type: str,
) -> bool:
    """
    Verify that the actual binary image matches
    the declared MIME type.
    """

    # JPEG
    if mime_type == "image/jpeg":
        return image_data.startswith(
            b"\xff\xd8\xff"
        )

    # PNG
    if mime_type == "image/png":
        return image_data.startswith(
            b"\x89PNG\r\n\x1a\n"
        )

    # WEBP
    if mime_type == "image/webp":
        return (
            len(image_data) >= 12
            and image_data[:4] == b"RIFF"
            and image_data[8:12] == b"WEBP"
        )

    return False


# ============================================================
# CLEAN MODEL OUTPUT
# ============================================================

def clean_generated_text(
    text: str,
) -> str:
    """
    Clean model output and keep only the final
    novel-style text.

    Handles:
    - <think>...</think>
    - unclosed <think>
    - Visual Analysis
    - Analysis
    - Planning
    - Drafting
    - Final Answer labels
    - markdown code fences
    """

    if not text:
        return ""

    text = text.strip()

    # --------------------------------------------------------
    # Remove normal <think>...</think> blocks
    # --------------------------------------------------------

    text = re.sub(
        r"<think>.*?</think>",
        "",
        text,
        flags=re.DOTALL | re.IGNORECASE,
    )

    # --------------------------------------------------------
    # Remove unclosed <think> block
    # --------------------------------------------------------

    text = re.sub(
        r"<think>.*$",
        "",
        text,
        flags=re.DOTALL | re.IGNORECASE,
    )

    text = text.strip()

    # --------------------------------------------------------
    # Remove reasoning sections if model generated them
    # --------------------------------------------------------

    reasoning_markers = [
        r"\*\*Visual Analysis:\*\*",
        r"Visual Analysis:",

        r"\*\*Image Analysis:\*\*",
        r"Image Analysis:",

        r"\*\*Analysis:\*\*",
        r"Analysis:",

        r"\*\*Reasoning:\*\*",
        r"Reasoning:",

        r"\*\*Planning:\*\*",
        r"Planning:",

        r"\*\*Drafting Sentence by Sentence:\*\*",
        r"Drafting Sentence by Sentence:",

        r"\*\*Drafting Attempt 1:\*\*",
        r"Drafting Attempt 1:",

        r"\*\*Drafting - Attempt 1:\*\*",
        r"Drafting - Attempt 1:",
    ]

    for marker in reasoning_markers:

        match = re.search(
            marker,
            text,
            flags=re.IGNORECASE,
        )

        if match:
            text = text[
                :match.start()
            ].strip()

    # --------------------------------------------------------
    # If "Final Answer" exists, keep text after it
    # --------------------------------------------------------

    final_markers = [
        r"\*\*Final Answer:\*\*",
        r"Final Answer:",

        r"\*\*Final:\*\*",
        r"Final:",
    ]

    for marker in final_markers:

        match = re.search(
            marker,
            text,
            flags=re.IGNORECASE,
        )

        if match:
            text = text[
                match.end():
            ].strip()

            break

    # --------------------------------------------------------
    # Remove markdown code fences
    # --------------------------------------------------------

    text = re.sub(
        r"^```(?:text|markdown)?\s*",
        "",
        text,
        flags=re.IGNORECASE,
    )

    text = re.sub(
        r"\s*```$",
        "",
        text,
    )

    # --------------------------------------------------------
    # Remove common headings
    # --------------------------------------------------------

    text = re.sub(
        r"^(?:Novel|Scene|Description)\s*:\s*",
        "",
        text,
        flags=re.IGNORECASE,
    )

    # --------------------------------------------------------
    # Remove leftover think tags
    # --------------------------------------------------------

    text = re.sub(
        r"</?think>",
        "",
        text,
        flags=re.IGNORECASE,
    )

    # --------------------------------------------------------
    # Normalize whitespace
    # --------------------------------------------------------

    text = re.sub(
        r"\n{2,}",
        "\n",
        text,
    )

    text = re.sub(
        r"[ \t]{2,}",
        " ",
        text,
    )

    return text.strip()


# ============================================================
# REQUEST MODEL
# ============================================================

class ImageRequest(BaseModel):

    image_base64: str = Field(
        ...,
        min_length=1,
    )

    mime_type: str = "image/jpeg"

    # --------------------------------------------------------
    # MIME TYPE VALIDATION
    # --------------------------------------------------------

    @field_validator("mime_type")
    @classmethod
    def validate_mime_type(
        cls,
        value: str,
    ) -> str:

        value = value.lower().strip()

        if value not in ALLOWED_MIME_TYPES:
            raise ValueError(
                "Unsupported image type. "
                "Use JPEG, PNG, or WebP."
            )

        return value

    # --------------------------------------------------------
    # BASE64 VALIDATION
    # --------------------------------------------------------

    @field_validator("image_base64")
    @classmethod
    def validate_base64(
        cls,
        value: str,
    ) -> str:

        value = value.strip()

        # Base64 is approximately 4/3
        # of original binary size.
        max_base64_size = (
            MAX_IMAGE_SIZE * 4 // 3
        ) + 1024

        if len(value) > max_base64_size:
            raise ValueError(
                "Image is too large. "
                "Maximum size is 10 MB."
            )

        try:

            decoded = base64.b64decode(
                value,
                validate=True,
            )

        except (
            binascii.Error,
            ValueError,
        ):

            raise ValueError(
                "Invalid base64 image data."
            )

        if not decoded:
            raise ValueError(
                "Image data is empty."
            )

        if len(decoded) > MAX_IMAGE_SIZE:
            raise ValueError(
                "Image is too large. "
                "Maximum size is 10 MB."
            )

        return value

    # --------------------------------------------------------
    # ACTUAL IMAGE SIGNATURE VALIDATION
    # --------------------------------------------------------

    @model_validator(mode="after")
    def validate_actual_image(self):

        try:

            decoded = base64.b64decode(
                self.image_base64,
                validate=True,
            )

        except (
            binascii.Error,
            ValueError,
        ):

            raise ValueError(
                "Invalid base64 image data."
            )

        if not validate_image_signature(
            decoded,
            self.mime_type,
        ):

            raise ValueError(
                "Image content does not match "
                "the declared image type."
            )

        return self


# ============================================================
# RESPONSE MODEL
# ============================================================

class ImageResponse(BaseModel):

    success: bool

    novel_text: str = ""

    error: Optional[str] = None


# ============================================================
# IMAGE → NOVEL
# ============================================================

@router.post(
    "/novel",
    response_model=ImageResponse,
)
async def image_to_novel(
    request: ImageRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    # ========================================================
    # IMAGE RATE LIMIT
    # ========================================================

    # Free:
    #   10 images/hour
    #
    # Paid:
    #   1000 images/hour

    limit = (
        10
        if current_user.plan == "free"
        else 1000
    )

    allowed = image_rate_limiter.allow(
        key=f"user:{current_user.id}",
        max_requests=limit,
        window_minutes=60,
    )

    if not allowed:

        raise HTTPException(
            status_code=(
                status.HTTP_429_TOO_MANY_REQUESTS
            ),
            detail=(
                "Image request limit exceeded. "
                f"Limit: {limit} requests/hour."
            ),
            headers={
                "Retry-After": "3600"
            },
        )

    # ========================================================
    # GROQ VISION REQUEST
    # ========================================================

    try:

        completion = client.chat.completions.create(

            # ------------------------------------------------
            # Vision model
            # ------------------------------------------------

            model="qwen/qwen3.6-27b",

            # ------------------------------------------------
            # Messages
            # ------------------------------------------------

            messages=[
                {
                    "role": "user",

                    "content": [

                        # ------------------------------------
                        # TEXT INSTRUCTION
                        # ------------------------------------

                        {
                            "type": "text",

                            "text": (
                                "Look at the image carefully "
                                "and write ONLY the final "
                                "novel-style paragraph.\n\n"

                                "IMPORTANT RULES:\n"

                                "1. Return ONLY the final "
                                "paragraph.\n"

                                "2. Do NOT show reasoning.\n"

                                "3. Do NOT use <think> tags.\n"

                                "4. Do NOT write Visual Analysis.\n"

                                "5. Do NOT write Image Analysis.\n"

                                "6. Do NOT write Planning.\n"

                                "7. Do NOT write Drafting.\n"

                                "8. Do NOT describe your "
                                "instructions.\n"

                                "9. Do NOT repeat these rules.\n"

                                "10. Do NOT add a title "
                                "or heading.\n"

                                "11. Do NOT provide multiple "
                                "versions.\n"

                                "12. Write exactly 3-4 "
                                "sentences.\n"

                                "13. Use vivid, atmospheric "
                                "literary-fiction language.\n"

                                "14. Describe the visible "
                                "scene naturally.\n\n"

                                "Return the finished prose "
                                "directly."
                            ),
                        },

                        # ------------------------------------
                        # IMAGE
                        # ------------------------------------

                        {
                            "type": "image_url",

                            "image_url": {
                                "url": (
                                    f"data:{request.mime_type};"
                                    f"base64,"
                                    f"{request.image_base64}"
                                )
                            },
                        },
                    ],
                }
            ],

            # ------------------------------------------------
            # Disable visible reasoning
            # ------------------------------------------------

            reasoning_effort="none",

            # ------------------------------------------------
            # Generation settings
            # ------------------------------------------------

            temperature=0.7,

            max_completion_tokens=1024,

            top_p=0.95,

            stream=False,
        )

        # ====================================================
        # EXTRACT RESPONSE
        # ====================================================

        novel_text = ""

        if completion.choices:

            message = completion.choices[0].message

            if message and message.content:

                novel_text = message.content

        # ====================================================
        # CLEAN RESPONSE
        # ====================================================

        novel_text = clean_generated_text(
            novel_text
        )

        # ====================================================
        # EMPTY RESPONSE CHECK
        # ====================================================

        if not novel_text:

            logger.error(
                "Groq returned empty content. "
                "user_id=%s completion=%r",
                current_user.id,
                completion,
            )

            raise HTTPException(
                status_code=(
                    status.HTTP_502_BAD_GATEWAY
                ),
                detail=(
                    "The vision model returned "
                    "an empty response."
                ),
            )

        # ====================================================
        # SUCCESS
        # ====================================================

        return ImageResponse(
            success=True,
            novel_text=novel_text,
            error=None,
        )

    # ========================================================
    # HTTP EXCEPTION
    # ========================================================

    except HTTPException:
        raise

    # ========================================================
    # GROQ / UNKNOWN ERROR
    # ========================================================

    except Exception as exc:

        logger.exception(
            "Image-to-novel generation failed "
            "for user_id=%s",
            current_user.id,
        )

        # During development we expose the actual
        # error so debugging is easy.
        raise HTTPException(
            status_code=(
                status.HTTP_502_BAD_GATEWAY
            ),
            detail=(
                f"Vision model request failed: {str(exc)}"
            ),
        )
"""
Routes: Authentication
Description: User registration and login
Version: 2.1
"""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, EmailStr, field_validator

from database.connection import get_db
from models.user import User
from core.auth import hash_password, verify_password, create_access_token
from core.rate_limit import login_rate_limiter


router = APIRouter(prefix="/auth", tags=["Authentication"])


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: str = ""

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        value = value.strip()

        if len(value) < 8:
            raise ValueError(
                "Password must be at least 8 characters long."
            )

        if len(value) > 128:
            raise ValueError(
                "Password must not exceed 128 characters."
            )

        return value


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class AuthResponse(BaseModel):
    success: bool
    token: str = ""
    user_id: str = ""
    email: str = ""
    plan: str = ""
    message: str = ""


@router.post("/register", response_model=AuthResponse)
async def register(
    request: RegisterRequest,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(User).where(User.email == request.email)
    )

    existing = result.scalar_one_or_none()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    new_user = User(
        email=request.email,
        password_hash=hash_password(request.password),
        full_name=request.full_name.strip(),
        plan="free",
    )

    db.add(new_user)
    await db.flush()

    token = create_access_token(
        {
            "sub": str(new_user.id),
            "email": new_user.email,
        }
    )

    return AuthResponse(
        success=True,
        token=token,
        user_id=new_user.id,
        email=new_user.email,
        plan=new_user.plan,
        message="Registration successful!",
    )


@router.post("/login", response_model=AuthResponse)
async def login(
    request: LoginRequest,
    http_request: Request,
    db: AsyncSession = Depends(get_db),
):
    email_key = f"email:{request.email.lower().strip()}"

    client_ip = (
        http_request.client.host
        if http_request.client
        else "unknown"
    )

    ip_key = f"ip:{client_ip}"

    # Check rate limit before processing the login attempt.
    if (
        login_rate_limiter.is_blocked(email_key)
        or login_rate_limiter.is_blocked(ip_key)
    ):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please try again later.",
            headers={"Retry-After": "900"},
        )

    result = await db.execute(
        select(User).where(User.email == request.email)
    )

    user = result.scalar_one_or_none()
    print(
    "LOGIN DEBUG:",
    {
        "user_found": user is not None,
        "user_active": user.is_active if user else None,
        "password_valid": (
            verify_password(
                request.password,
                user.password_hash,
            )
            if user
            else None
        ),
    }
)

    # Failed login attempt.
    if (
        not user
        or not user.is_active
        or not verify_password(
            request.password,
            user.password_hash,
        )
    ):
        login_rate_limiter.record_failure(email_key)
        login_rate_limiter.record_failure(ip_key)

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Successful login — clear previous failed attempts.
    login_rate_limiter.reset(email_key)
    login_rate_limiter.reset(ip_key)

    token = create_access_token(
        {
            "sub": str(user.id),
            "email": user.email,
        }
    )

    return AuthResponse(
        success=True,
        token=token,
        user_id=user.id,
        email=user.email,
        plan=user.plan,
        message="Login successful!",
    )
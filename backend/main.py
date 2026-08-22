from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from database.connection import init_db
from api.routes import (
    auth,
    analyze,
    user,
    image,
    grammar,
    pronunciation,
    pdf,
    pos,
    billing,
    vocabulary,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
)


# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=[
        "GET",
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
        "OPTIONS",
    ],
    allow_headers=[
        "Authorization",
        "Content-Type",
    ],
)


# API routes
app.include_router(auth.router, prefix="/api/v1")
app.include_router(analyze.router, prefix="/api/v1")
app.include_router(user.router, prefix="/api/v1")
app.include_router(image.router, prefix="/api/v1")
app.include_router(grammar.router, prefix="/api/v1")
app.include_router(pronunciation.router, prefix="/api/v1")
app.include_router(pdf.router, prefix="/api/v1")
app.include_router(pos.router, prefix="/api/v1")
app.include_router(billing.router, prefix="/api/v1")
app.include_router(vocabulary.router, prefix="/api/v1")


@app.get("/")
async def root():
    return {
        "success": True,
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "supported_languages": settings.SUPPORTED_LANGUAGES,
    }
@app.get("/healthz")
async def healthz():
    return {"status": "ok"}
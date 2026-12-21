"""FastAPI application entry point."""

import os

from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI

from app.api.routes.analysis import router as analysis_router
from app.api.routes.documents import router as documents_router
from app.api.routes.health import router as health_router
from app.core.request_size_limit import UploadBodyLimitMiddleware
from app.core.upload_limits import MAX_ANALYSIS_REQUEST_BODY_BYTES, MAX_REQUEST_BODY_BYTES

app = FastAPI(title="OfferShield API", version="0.1.0")
frontend_origins = [
    origin.strip()
    for origin in os.environ.get(
        "OFFERSHIELD_FRONTEND_ORIGINS", "http://localhost:3000"
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=frontend_origins,
    allow_credentials=False,
    allow_methods=["POST"],
    allow_headers=["Content-Type"],
)
app.add_middleware(
    UploadBodyLimitMiddleware,
    path="/documents/extract",
    max_bytes=MAX_REQUEST_BODY_BYTES,
)
app.add_middleware(
    UploadBodyLimitMiddleware,
    path="/analysis",
    max_bytes=MAX_ANALYSIS_REQUEST_BODY_BYTES,
)
app.include_router(health_router)
app.include_router(documents_router)
app.include_router(analysis_router)

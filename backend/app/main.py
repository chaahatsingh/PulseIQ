import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.analytics import router as analytics_router
from app.api.v1.content import router as content_router
from app.api.v1.overview import router as overview_router
from app.api.v1.topics import router as topics_router

app = FastAPI(title="PulseIQ")

# Browser origins allowed to call the API (the React dev server by default); comma-separated override.
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_methods=["GET"], allow_headers=["*"])

API_V1_PREFIX = "/api/v1"

app.include_router(content_router, prefix=API_V1_PREFIX)
app.include_router(topics_router, prefix=API_V1_PREFIX)
app.include_router(analytics_router, prefix=API_V1_PREFIX)
app.include_router(overview_router, prefix=API_V1_PREFIX)


@app.get("/")
def root():
    return {"message": "PulseIQ Backend Running"}


@app.get("/health")
def health():
    return {"status": "ok"}

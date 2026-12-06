from fastapi import FastAPI

from app.api.v1.analytics import router as analytics_router
from app.api.v1.content import router as content_router
from app.api.v1.overview import router as overview_router
from app.api.v1.topics import router as topics_router

app = FastAPI(title="PulseIQ")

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

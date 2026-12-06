from contextlib import asynccontextmanager

from fastapi import FastAPI, Request

from app.model import SentimentPredictor, TransformerSentimentModel
from app.schemas import PredictRequest, PredictResponse


def create_app(predictor: SentimentPredictor | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Load once at startup (slow: reads ~500 MB of weights), not per request.
        app.state.predictor = predictor or TransformerSentimentModel()
        yield

    app = FastAPI(title="PulseIQ ML Service", lifespan=lifespan)

    @app.get("/health")
    def health(request: Request):
        return {"status": "ok", "model": request.app.state.predictor.model_name}

    # Plain `def` (not async): FastAPI runs it in a thread pool, so CPU-bound
    # inference doesn't block the event loop and /health stays responsive.
    @app.post("/predict", response_model=PredictResponse)
    def predict(payload: PredictRequest, request: Request):
        predictor: SentimentPredictor = request.app.state.predictor
        return PredictResponse(model=predictor.model_name, results=predictor.predict(payload.texts))

    return app


app = create_app()

"""FastAPI entrypoint for the LingoGuide AI backend."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.core.config import settings
from backend.core.logging_config import configure_logging
from backend.routes.chat import router as chat_router
from backend.routes.image import router as image_router
from backend.routes.progress import router as progress_router
from backend.routes.speech import router as speech_router

configure_logging()

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Multimodal language learning assistant with chat, speech, and image understanding.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    """Simple health endpoint for local testing and deployment checks."""
    return {"status": "ok"}


app.include_router(chat_router, prefix="/chat", tags=["chat"])
app.include_router(speech_router, prefix="/speech", tags=["speech"])
app.include_router(image_router, prefix="/image", tags=["image"])
app.include_router(progress_router, prefix="/progress", tags=["progress"])

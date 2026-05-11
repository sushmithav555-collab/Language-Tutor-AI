"""Image learning endpoint."""

import logging
from tempfile import NamedTemporaryFile

from fastapi import APIRouter, File, HTTPException, UploadFile

from backend.models.schemas import ImageResponse
from backend.services.image_service import ImageLearningService

router = APIRouter()
logger = logging.getLogger(__name__)
image_service = ImageLearningService()


@router.post("", response_model=ImageResponse)
async def analyze_image(image: UploadFile = File(...)) -> ImageResponse:
    """Generate an educational caption and vocabulary lessons from an image."""
    try:
        suffix = f"_{image.filename}" if image.filename else ".png"
        with NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
            temp_file.write(await image.read())
            temp_path = temp_file.name
        return await image_service.describe_image(temp_path)
    except ValueError as exc:
        logger.warning("Validation error in image route: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # pragma: no cover - defensive API boundary
        logger.exception("Unexpected image processing failure")
        raise HTTPException(status_code=500, detail="Unable to analyze the image right now.") from exc

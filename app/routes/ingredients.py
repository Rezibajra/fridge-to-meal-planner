from fastapi import APIRouter, UploadFile, File, HTTPException

from app.services.gemini_service import GeminiService

router = APIRouter(
    prefix="/ingredients",
    tags=["Ingredients"]
)


@router.post("/extract")
async def extract_ingredients(
    image: UploadFile = File(...)
):

    allowed_types = ["image/jpeg", "image/png", "image/webp"]

    if image.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Only JPEG, PNG and WEBP images are allowed."
        )

    image_bytes = await image.read()

    if not image_bytes:
        raise HTTPException(
            status_code=400,
            detail="Uploaded image is empty."
        )

    try:
        gemini = GeminiService()

        result = gemini.extract_ingredients(
            image_bytes=image_bytes,
            mime_type=image.content_type
        )

        return {
            "status": "success",
            "ingredients": result
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )
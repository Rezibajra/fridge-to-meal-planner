from fastapi import APIRouter, UploadFile, File, HTTPException

from app.services.gemini_service import GeminiService

router = APIRouter(
    prefix="/ingredients",
    tags=["Ingredients"]
)

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

ALLOWED_TYPES = [
    "image/jpeg",
    "image/png",
    "image/webp"
]


@router.post("/extract")
async def extract_ingredients(
    image: UploadFile = File(...)
):

    if image.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Only JPEG, PNG and WEBP images are allowed."
        )

    image_bytes = await image.read(MAX_FILE_SIZE + 1)

    if not image_bytes:
        raise HTTPException(
            status_code=400,
            detail="Uploaded image is empty."
        )

    if len(image_bytes) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Image size must not exceed 10 MB."
        )

    try:
        gemini = GeminiService()

        result = gemini.extract_ingredients(
            image_bytes=image_bytes,
            mime_type=image.content_type
        )

        return {
            "status": "success",
            "ingredients": [
                ingredient.model_dump()
                for ingredient in result.ingredients
            ]
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Ingredient extraction failed. Please try again."
        )

    finally:
        await image.close()
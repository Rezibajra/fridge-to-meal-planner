from fastapi import APIRouter, HTTPException
from app.services.gemini_service import GeminiService

router = APIRouter(
    prefix="/gemini",
    tags=["Gemini AI"]
)


@router.get("/test")
def test_gemini():

    try:
        gemini = GeminiService()

        response = gemini.generate_response(
            "Suggest three simple meals using eggs and tomatoes."
        )

        return {
            "status": "success",
            "response": response
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )
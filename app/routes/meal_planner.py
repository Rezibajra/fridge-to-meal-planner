from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.ingredient import Ingredient as IngredientModel
from app.schemas.recipe import MealPlanResponse
from app.services.gemini_service import GeminiService


router = APIRouter(
    prefix="/meal-planner",
    tags=["Meal Planner"]
)


@router.post("/plan", response_model=MealPlanResponse)
async def create_meal_plan(
    image: UploadFile = File(...),
    dietary_preferences: list[str] = Form(default=[]),
    servings: int = Form(default=2, ge=1, le=10),
    max_prep_time_minutes: Optional[int] = Form(default=None, gt=0),
    db: Session = Depends(get_db)
):
    # Step 1: Validate image format
    allowed_types = ["image/jpeg", "image/png", "image/webp"]

    if image.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Only JPEG, PNG and WEBP images are supported."
        )

    image_bytes = await image.read()

    if len(image_bytes) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail="Image size must not exceed 10MB."
        )

    gemini = GeminiService()

    try:
        # Step 2: Extract ingredients from refrigerator photo
        extraction = gemini.extract_ingredients(
            image_bytes=image_bytes,
            mime_type=image.content_type
        )

        if not extraction.ingredients:
            raise HTTPException(
                status_code=400,
                detail="No ingredients detected in the image."
            )

        # Step 3: Save extracted ingredients to database
        available_ingredients = []

        for item in extraction.ingredients:
            ingredient = IngredientModel(
                name=item.name,
                quantity=item.quantity,
                confidence=item.confidence,
                condition=item.condition,
                source="ai"
            )

            db.add(ingredient)

            available_ingredients.append({
                "name": item.name,
                "quantity": item.quantity
            })

        db.flush()

        # Step 4: Generate recipes
        recommendations = gemini.generate_recipes(
            ingredients=available_ingredients,
            dietary_preferences=dietary_preferences,
            servings=servings,
            max_prep_time_minutes=max_prep_time_minutes
        )

        # Step 5: Commit database changes
        db.commit()

        # Step 6: Return complete meal plan
        return {
            "detected_ingredients": extraction.ingredients,
            "recipes": recommendations.recipes
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=502,
            detail=f"Meal planning failed: {str(e)}"
        )
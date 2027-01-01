from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.ingredient import Ingredient as IngredientModel
from app.schemas.recipe import RecipeRequest, RecipeRecommendations
from app.services.gemini_service import GeminiService
from datetime import date

router = APIRouter(
    prefix="/recipes",
    tags=["Recipes"]
)


@router.post("/recommend", response_model=RecipeRecommendations)
def recommend_recipes(
    request: RecipeRequest,
    db: Session = Depends(get_db)
):
    # Step 1: Retrieve available ingredients from database
    ingredients = db.query(IngredientModel).filter(
        (
            IngredientModel.quantity_value.is_(None)
            | (IngredientModel.quantity_value > 0)
        ),
        (
            IngredientModel.expiry_date.is_(None)
            | (IngredientModel.expiry_date >= date.today())
        )
    ).all()

    if not ingredients:
        raise HTTPException(
            status_code=400,
            detail="No ingredients found in your inventory."
        )

    # Step 2: Prepare ingredient information for Gemini
    available_ingredients = []

    for ingredient in ingredients:
        quantity_info = ingredient.quantity

        if ingredient.quantity_value is not None:
            quantity_info = (
                f"{ingredient.quantity_value:g} "
                f"{ingredient.quantity_unit or ''}"
            ).strip()

        available_ingredients.append({
            "name": ingredient.name,
            "quantity": quantity_info
        })

    # Step 3: Generate recipe recommendations
    try:
        gemini = GeminiService()

        recommendations = gemini.generate_recipes(
            ingredients=available_ingredients,
            dietary_preferences=request.dietary_preferences,
            servings=request.servings,
            max_prep_time_minutes=request.max_prep_time_minutes
        )

        return recommendations

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Failed to generate recipe recommendations. Please try again."
        )
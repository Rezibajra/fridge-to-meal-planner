from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.ingredient import Ingredient as IngredientModel
from app.schemas.recipe import RecipeRequest, RecipeRecommendations
from app.services.gemini_service import GeminiService
from datetime import date
from app.models.recipe import RecipeHistory
from app.schemas.recipe import RecipeHistoryResponse, FavoriteUpdate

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
            "quantity": quantity_info,
            "quantity_value": ingredient.quantity_value,
            "quantity_unit": ingredient.quantity_unit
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

@router.get("/history", response_model=list[RecipeHistoryResponse])
def get_recipe_history(db: Session = Depends(get_db)):

    recipes = db.query(RecipeHistory).order_by(
        RecipeHistory.created_at.desc()
    ).all()

    return recipes

@router.get("/history/{recipe_id}", response_model=RecipeHistoryResponse)
def get_recipe_history_by_id(
    recipe_id: int,
    db: Session = Depends(get_db)
):
    recipe = db.query(RecipeHistory).filter(
        RecipeHistory.id == recipe_id
    ).first()

    if not recipe:
        raise HTTPException(
            status_code=404,
            detail="Recipe not found"
        )

    return recipe

@router.delete("/history/{recipe_id}")
def delete_recipe_history(
    recipe_id: int,
    db: Session = Depends(get_db)
):
    recipe = db.query(RecipeHistory).filter(
        RecipeHistory.id == recipe_id
    ).first()

    if not recipe:
        raise HTTPException(
            status_code=404,
            detail="Recipe not found"
        )

    db.delete(recipe)
    db.commit()

    return {
        "message": "Recipe deleted successfully",
        "recipe_id": recipe_id
    }

@router.patch("/history/{recipe_id}/favorite")
def update_recipe_favorite(
    recipe_id: int,
    favorite_data: FavoriteUpdate,
    db: Session = Depends(get_db)
):
    recipe = db.query(RecipeHistory).filter(
        RecipeHistory.id == recipe_id
    ).first()

    if not recipe:
        raise HTTPException(
            status_code=404,
            detail="Recipe not found"
        )

    recipe.is_favorite = favorite_data.is_favorite

    db.commit()
    db.refresh(recipe)

    return {
        "message": "Recipe favorite status updated successfully",
        "recipe": RecipeHistoryResponse.model_validate(recipe).model_dump()
    }

@router.get("/favorites", response_model=list[RecipeHistoryResponse])
def get_favorite_recipes(db: Session = Depends(get_db)):
    favorite_recipes = db.query(RecipeHistory).filter(
        RecipeHistory.is_favorite.is_(True)
    ).order_by(
        RecipeHistory.created_at.desc()
    ).all()

    return favorite_recipes
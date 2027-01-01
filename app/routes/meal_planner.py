from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.ingredient import Ingredient as IngredientModel
from app.schemas.recipe import MealPlanResponse
from app.models.recipe import RecipeHistory
from app.services.gemini_service import GeminiService
from sqlalchemy import func
from datetime import date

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
        seen_names = set()

        for item in extraction.ingredients:
            ingredient_name = item.name.strip()
            normalized_name = ingredient_name.lower()

            # Prevent duplicates within the uploaded image
            if normalized_name in seen_names:
                continue

            seen_names.add(normalized_name)

            # Check whether this ingredient already exists
            existing_ingredient = db.query(IngredientModel).filter(
                func.lower(func.trim(IngredientModel.name)) == normalized_name
            ).first()

            if existing_ingredient:

                # Update existing AI-detected inventory records
                if existing_ingredient.source == "ai":
                    existing_ingredient.quantity = item.quantity
                    existing_ingredient.confidence = item.confidence
                    existing_ingredient.condition = item.condition

            else:

                # Create a new record if the ingredient doesn't exist
                ingredient = IngredientModel(
                    name=ingredient_name,
                    quantity=item.quantity,
                    confidence=item.confidence,
                    condition=item.condition,
                    source="ai"
                )

                db.add(ingredient)

            # Include every detected ingredient for recipe generation
            available_ingredients.append({
                "name": ingredient_name,
                "quantity": item.quantity
            })

        db.flush()

        # Step 4: Retrieve available ingredients from database
        available_inventory = db.query(IngredientModel).filter(
            (
                IngredientModel.quantity_value.is_(None)
                | (IngredientModel.quantity_value > 0)
            ),
            (
                IngredientModel.expiry_date.is_(None)
                | (IngredientModel.expiry_date >= date.today())
            )
        ).all()


        # Prepare ingredients for Gemini
        available_ingredients = []

        for ingredient in available_inventory:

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


        # Step 5: Generate recipes using saved inventory
        recommendations = gemini.generate_recipes(
            ingredients=available_ingredients,
            dietary_preferences=dietary_preferences,
            servings=servings,
            max_prep_time_minutes=max_prep_time_minutes
        )

        # Calculate ingredient matching score for each recipe
        for recipe in recommendations.recipes:

            available_count = len(recipe.ingredients_used)
            missing_count = len(recipe.missing_ingredients)

            total_count = available_count + missing_count

            if total_count > 0:
                recipe.matching_score = round(
                    (available_count / total_count) * 100,
                    2
                )
            else:
                recipe.matching_score = 0

        # Step 6: Save generated recipes to history
        for recipe in recommendations.recipes:

            saved_recipe = RecipeHistory(
                recipe_name=recipe.recipe_name,
                description=recipe.description,
                prep_time_minutes=recipe.prep_time_minutes,
                servings=recipe.servings,
                ingredients_used=recipe.ingredients_used,
                missing_ingredients=recipe.missing_ingredients,
                instructions=recipe.instructions
            )

            db.add(saved_recipe)

        db.commit()

        # Step 7: Return complete meal plan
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
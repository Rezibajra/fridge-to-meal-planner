from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.exc import SQLAlchemyError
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

def normalize_ingredient_name(name: str) -> str:
    name = name.strip().lower()

    # Handle common plural forms
    if name.endswith("ies"):
        name = name[:-3] + "y"
    elif name.endswith("oes"):
        name = name[:-2]
    elif name.endswith("s") and not name.endswith("ss"):
        name = name[:-1]

    return name

def normalize_unit(unit: str) -> Optional[str]:
    """Normalize common ingredient measurement units."""

    if not unit:
        return None

    unit = unit.strip().lower()

    unit_aliases = {
        "gram": "g",
        "grams": "g",
        "g": "g",

        "kilogram": "kg",
        "kilograms": "kg",
        "kg": "kg",

        "millilitre": "ml",
        "millilitres": "ml",
        "milliliter": "ml",
        "milliliters": "ml",
        "ml": "ml",

        "litre": "l",
        "litres": "l",
        "liter": "l",
        "liters": "l",
        "l": "l",

        "piece": "pieces",
        "pieces": "pieces",
        "pcs": "pieces",
        "pc": "pieces",
    }

    return unit_aliases.get(unit)


def convert_quantity(value: float, unit: str):
    """Convert quantities into standard base units."""

    normalized_unit = normalize_unit(unit)

    if normalized_unit is None:
        return None, None

    conversion_factors = {
        "kg": ("weight", 1000),
        "g": ("weight", 1),

        "l": ("volume", 1000),
        "ml": ("volume", 1),

        "pieces": ("count", 1)
    }

    dimension, factor = conversion_factors[normalized_unit]

    return value * factor, dimension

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

    try:
        # Step 1: Read and validate uploaded image
        MAX_FILE_SIZE = 10 * 1024 * 1024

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

        gemini = GeminiService()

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
                    existing_ingredient.quantity_value = item.quantity_value
                    existing_ingredient.quantity_unit = item.quantity_unit
                    existing_ingredient.confidence = item.confidence
                    existing_ingredient.condition = item.condition

            else:

                # Create a new record if the ingredient doesn't exist
                ingredient = IngredientModel(
                    name=ingredient_name,
                    quantity=item.quantity,
                    quantity_value=item.quantity_value,
                    quantity_unit=item.quantity_unit,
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
                "quantity": quantity_info,
                "quantity_value": ingredient.quantity_value,
                "quantity_unit": ingredient.quantity_unit
            })


        # Step 5: Generate recipes using saved inventory
        recommendations = gemini.generate_recipes(
            ingredients=available_ingredients,
            dietary_preferences=dietary_preferences,
            servings=servings,
            max_prep_time_minutes=max_prep_time_minutes
        )

        # Calculate ingredient matching score using actual inventory quantities
        # Create an inventory lookup using normalized ingredient names
        # Validate recipe ingredients against actual inventory quantities

        inventory_by_name = {
            normalize_ingredient_name(ingredient["name"]): ingredient
            for ingredient in available_ingredients
        }

        for recipe in recommendations.recipes:

            verified_available = []
            verified_missing = []
            verified_insufficient = []
            quantity_unknown = []

            seen_ingredients = set()

            if recipe.required_ingredients:

                for required in recipe.required_ingredients:

                    ingredient_name = required.name.strip()
                    normalized_name = normalize_ingredient_name(ingredient_name)

                    if normalized_name in seen_ingredients:
                        continue

                    seen_ingredients.add(normalized_name)

                    inventory_item = inventory_by_name.get(normalized_name)

                    # Ingredient does not exist in inventory
                    if inventory_item is None:
                        verified_missing.append(ingredient_name)
                        continue

                    available_value = inventory_item["quantity_value"]
                    available_unit = inventory_item["quantity_unit"]

                    required_value = required.quantity_value
                    required_unit = required.quantity_unit

                    # Invalid or unavailable quantity information
                    if (
                        available_value is None
                        or not available_unit
                        or required_value is None
                        or not required_unit
                        or available_value < 0
                        or required_value <= 0
                    ):
                        quantity_unknown.append(ingredient_name)
                        continue

                    # Convert quantities into comparable base units
                    available_base, available_dimension = convert_quantity(
                        available_value,
                        available_unit
                    )

                    required_base, required_dimension = convert_quantity(
                        required_value,
                        required_unit
                    )

                    # Cannot reliably compare incompatible units
                    if (
                        available_base is None
                        or required_base is None
                        or available_dimension != required_dimension
                    ):
                        quantity_unknown.append(ingredient_name)
                        continue

                    # Compare available quantity with required quantity
                    if available_base >= required_base:
                        verified_available.append(ingredient_name)
                    else:
                        verified_insufficient.append(ingredient_name)

            else:

                # Fallback when required ingredient quantities are unavailable
                all_recipe_ingredients = (
                    recipe.ingredients_used + recipe.missing_ingredients
                )

                for ingredient_name in all_recipe_ingredients:

                    normalized_name = normalize_ingredient_name(ingredient_name)

                    if normalized_name in seen_ingredients:
                        continue

                    seen_ingredients.add(normalized_name)

                    if normalized_name in inventory_by_name:
                        quantity_unknown.append(ingredient_name)
                    else:
                        verified_missing.append(ingredient_name)

            # Update recipe ingredient classifications
            recipe.ingredients_used = verified_available
            recipe.missing_ingredients = verified_missing
            recipe.insufficient_ingredients = verified_insufficient
            recipe.quantity_unknown_ingredients = quantity_unknown

            # Calculate inventory matching score
            total_count = (
                len(verified_available)
                + len(verified_missing)
                + len(verified_insufficient)
                + len(quantity_unknown)
            )

            recipe.matching_score = (
                round((len(verified_available) / total_count) * 100, 2)
                if total_count > 0
                else 0
            )


        # Sort recipes by matching score
        recommendations.recipes.sort(
            key=lambda recipe: recipe.matching_score,
            reverse=True
        )

        # Step 6: Save generated recipes to history
        for recipe in recommendations.recipes:

            saved_recipe = RecipeHistory(
                recipe_name=recipe.recipe_name,
                description=recipe.description,
                prep_time_minutes=recipe.prep_time_minutes,
                servings=recipe.servings,
                ingredients_used=recipe.ingredients_used,
                missing_ingredients=recipe.missing_ingredients,
                instructions=recipe.instructions,
                required_ingredients=[
                    item.model_dump()
                    for item in recipe.required_ingredients
                ],
                insufficient_ingredients=recipe.insufficient_ingredients,
                quantity_unknown_ingredients=recipe.quantity_unknown_ingredients,
                matching_score=recipe.matching_score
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

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Database operation failed during meal planning."
        )

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=502,
            detail="Meal planning failed. Please try again."
        )

    finally:
        await image.close()
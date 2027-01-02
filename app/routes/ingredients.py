from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException,
    Depends
)
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.ingredient import Ingredient as IngredientModel
from app.schemas.inventory import (
    IngredientCreate,
    IngredientUpdate,
    IngredientResponse,
    IngredientConsume
)

from app.services.gemini_service import GeminiService
from sqlalchemy.exc import SQLAlchemyError
from datetime import date, timedelta
from fastapi import Query

router = APIRouter(
    prefix="/ingredients",
    tags=["Ingredients"]
)


MAX_FILE_SIZE = 10 * 1024 * 1024

ALLOWED_TYPES = [
    "image/jpeg",
    "image/png",
    "image/webp"
]


# ---------------------------------
# 1. Extract ingredients from image
# ---------------------------------
@router.post("/extract")
async def extract_ingredients(
    image: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    if image.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Only JPEG, PNG and WEBP images are allowed."
        )

    try:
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

        # Step 1: Extract ingredients using Gemini
        try:
            gemini = GeminiService()

            result = gemini.extract_ingredients(
                image_bytes=image_bytes,
                mime_type=image.content_type
            )

        except Exception:
            raise HTTPException(
                status_code=502,
                detail="Ingredient extraction failed. Please try again."
            )

        # Step 2: Synchronize extracted ingredients with inventory
        saved_ingredients = []
        seen_names = set()

        for item in result.ingredients:

            ingredient_name = item.name.strip()
            normalized_name = ingredient_name.lower()

            # Skip empty names and duplicates within the same image
            if not normalized_name or normalized_name in seen_names:
                continue

            seen_names.add(normalized_name)

            # Check whether ingredient already exists
            existing_ingredient = db.query(IngredientModel).filter(
                func.lower(func.trim(IngredientModel.name))
                == normalized_name
            ).first()

            if existing_ingredient:

                # Update AI-generated records only
                if existing_ingredient.source == "ai":

                    existing_ingredient.quantity = item.quantity
                    existing_ingredient.quantity_value = item.quantity_value
                    existing_ingredient.quantity_unit = item.quantity_unit
                    existing_ingredient.confidence = item.confidence
                    existing_ingredient.condition = item.condition

                # Preserve manually entered records
                saved_ingredients.append(existing_ingredient)

            else:

                # Create a new AI-generated ingredient
                new_ingredient = IngredientModel(
                    name=ingredient_name,
                    quantity=item.quantity,
                    quantity_value=item.quantity_value,
                    quantity_unit=item.quantity_unit,
                    confidence=item.confidence,
                    condition=item.condition,
                    source="ai"
                )

                db.add(new_ingredient)
                saved_ingredients.append(new_ingredient)

        # Step 3: Save changes to SQLite
        try:
            db.commit()

            for ingredient in saved_ingredients:
                db.refresh(ingredient)

        except SQLAlchemyError:
            db.rollback()
            raise HTTPException(
                status_code=500,
                detail="Failed to save ingredients to the database."
            )

        # Step 4: Return synchronized ingredients
        return {
            "status": "success",
            "message": "Ingredients extracted and synchronized successfully.",
            "ingredients": [
                IngredientResponse.model_validate(item).model_dump()
                for item in saved_ingredients
            ]
        }

    finally:
        await image.close()


# ---------------------------------
# 2. Add ingredient manually
# ---------------------------------

@router.post("/", response_model=IngredientResponse, status_code=201)
def add_ingredient(
    ingredient: IngredientCreate,
    db: Session = Depends(get_db)
):

    db_ingredient = IngredientModel(
        name=ingredient.name.strip(),
        quantity=ingredient.quantity,
        condition=ingredient.condition,
        source="manual"
    )

    db.add(db_ingredient)
    db.commit()
    db.refresh(db_ingredient)

    return db_ingredient


# ---------------------------------
# 3. Get all ingredients
# ---------------------------------

@router.get("/", response_model=list[IngredientResponse])
def get_ingredients(
    db: Session = Depends(get_db)
):

    ingredients = db.query(IngredientModel).all()

    return ingredients

@router.get("/low-stock", response_model=list[IngredientResponse])
def get_low_stock_ingredients(db: Session = Depends(get_db)):

    ingredients = db.query(IngredientModel).filter(
        IngredientModel.quantity_value.isnot(None),
        IngredientModel.low_stock_threshold.isnot(None),
        IngredientModel.quantity_value <= IngredientModel.low_stock_threshold
    ).all()

    return ingredients

@router.get("/expiry")
def get_expiry_status(
    days: int = Query(default=3, ge=0, le=365),
    db: Session = Depends(get_db)
):
    today = date.today()
    upcoming_date = today + timedelta(days=days)

    ingredients = db.query(IngredientModel).filter(
        IngredientModel.expiry_date.isnot(None)
    ).all()

    expired = []
    expiring_soon = []

    for ingredient in ingredients:
        item = IngredientResponse.model_validate(ingredient).model_dump()

        if ingredient.expiry_date < today:
            expired.append(item)

        elif ingredient.expiry_date <= upcoming_date:
            expiring_soon.append(item)

    return {
        "expired": expired,
        "expiring_soon": expiring_soon
    }

# ---------------------------------
# 4. Get ingredient by ID
# ---------------------------------

@router.get("/{ingredient_id}", response_model=IngredientResponse)
def get_ingredient(
    ingredient_id: int,
    db: Session = Depends(get_db)
):

    ingredient = db.query(IngredientModel).filter(
        IngredientModel.id == ingredient_id
    ).first()

    if not ingredient:
        raise HTTPException(
            status_code=404,
            detail="Ingredient not found."
        )

    return ingredient


# ---------------------------------
# 5. Update ingredient
# ---------------------------------

@router.put("/{ingredient_id}", response_model=IngredientResponse)
def update_ingredient(
    ingredient_id: int,
    updated_data: IngredientUpdate,
    db: Session = Depends(get_db)
):

    ingredient = db.query(IngredientModel).filter(
        IngredientModel.id == ingredient_id
    ).first()

    if not ingredient:
        raise HTTPException(
            status_code=404,
            detail="Ingredient not found."
        )

    update_values = updated_data.model_dump(
        exclude_unset=True
    )

    for key, value in update_values.items():
        if isinstance(value, str) and not value.strip():
            raise HTTPException(
                status_code=422,
                detail=f"{key} cannot be empty."
            )

        setattr(ingredient, key, value.strip() if isinstance(value, str) else value)

    db.commit()
    db.refresh(ingredient)

    return ingredient


# ---------------------------------
# 6. Delete ingredient
# ---------------------------------

@router.delete("/{ingredient_id}")
def delete_ingredient(
    ingredient_id: int,
    db: Session = Depends(get_db)
):

    ingredient = db.query(IngredientModel).filter(
        IngredientModel.id == ingredient_id
    ).first()

    if not ingredient:
        raise HTTPException(
            status_code=404,
            detail="Ingredient not found."
        )

    db.delete(ingredient)
    db.commit()

    return {
        "message": "Ingredient deleted successfully."
    }

@router.post("/{ingredient_id}/consume", response_model=IngredientResponse)
def consume_ingredient(
    ingredient_id: int,
    data: IngredientConsume,
    db: Session = Depends(get_db)
):
    # Find ingredient
    ingredient = db.query(IngredientModel).filter(
        IngredientModel.id == ingredient_id
    ).first()

    if not ingredient:
        raise HTTPException(
            status_code=404,
            detail="Ingredient not found."
        )

    # Check whether numeric quantity is available
    if ingredient.quantity_value is None:
        raise HTTPException(
            status_code=400,
            detail="This ingredient does not have a numeric quantity."
        )

    # Prevent consuming more than available
    if data.quantity_used > ingredient.quantity_value:
        raise HTTPException(
            status_code=400,
            detail="Insufficient ingredient quantity."
        )

    try:
        # Reduce available quantity
        remaining_quantity = round(
            ingredient.quantity_value - data.quantity_used,
            3
        )

        ingredient.quantity_value = max(remaining_quantity, 0)

        # Update readable quantity
        unit = ingredient.quantity_unit or ""

        ingredient.quantity = (
            f"{ingredient.quantity_value:g} {unit}".strip()
        )

        db.commit()
        db.refresh(ingredient)

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to update ingredient quantity."
        )

    return ingredient
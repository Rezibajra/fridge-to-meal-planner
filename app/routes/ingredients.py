from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException,
    Depends
)

from sqlalchemy.orm import Session

from app.database import get_db
from app.models.ingredient import Ingredient as IngredientModel
from app.schemas.inventory import (
    IngredientCreate,
    IngredientUpdate,
    IngredientResponse
)

from app.services.gemini_service import GeminiService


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

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Ingredient extraction failed. Please try again."
        )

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
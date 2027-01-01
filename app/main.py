from fastapi import FastAPI

from app.routes import gemini, ingredients, recipes, meal_planner

from app.database import engine, Base
from app.models.ingredient import Ingredient
from app.models.recipe import RecipeHistory

# Create database tables
Base.metadata.create_all(bind=engine)


app = FastAPI(
    title="Fridge-to-Meal Planner",
    description="AI-powered meal planning application",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "Welcome to Fridge-to-Meal Planner API!"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


app.include_router(gemini.router)
app.include_router(ingredients.router)
app.include_router(recipes.router)
app.include_router(meal_planner.router)
import base64

from google import genai

from app.config import GEMINI_API_KEY, GEMINI_MODEL
from app.schemas.ingredient import IngredientExtraction
from app.schemas.recipe import RecipeRecommendations

class GeminiService:

    def __init__(self):

        if not GEMINI_API_KEY:
            raise ValueError("Gemini API key is missing!")

        self.client = genai.Client(
            api_key=GEMINI_API_KEY
        )

    def generate_response(self, prompt: str):

        interaction = self.client.interactions.create(
            model=GEMINI_MODEL,
            input=prompt,
            store=False
        )

        return interaction.output_text

    def extract_ingredients(
        self,
        image_bytes: bytes,
        mime_type: str
    ):

        image_base64 = base64.b64encode(
            image_bytes
        ).decode("utf-8")

        prompt = """
        Analyze the refrigerator image and identify all visible
        food ingredients.

        Instructions:
        1. Identify only ingredients that are actually visible.
        2. Do not invent or assume hidden ingredients.
        3. Estimate quantities only when reasonably possible.
        4. Return the estimated quantity in the existing quantity field
        as a readable description.
        5. Return quantity_value as a numeric value whenever the
        quantity can be reasonably estimated.
        6. Return quantity_unit using standardized units:
        - g for grams
        - kg for kilograms
        - ml for millilitres
        - l for litres
        - pieces for countable items
        7. If the quantity cannot be reasonably estimated,
        return null for both quantity_value and quantity_unit.
        8. Do not invent precise measurements from unclear images.
        9. Use Unknown when condition cannot be determined.
        10. Assign a confidence score between 0 and 1.
        11. If no ingredients are identifiable, return an empty list.

        Important:
        - quantity must remain a readable string.
        - quantity_value must be numeric, not a string.
        - quantity_unit must use the standardized units above.
        - Ensure quantity_value and quantity_unit are consistent.
        """

        interaction = self.client.interactions.create(
            model=GEMINI_MODEL,
            input=[
                {
                    "type": "text",
                    "text": prompt
                },
                {
                    "type": "image",
                    "data": image_base64,
                    "mime_type": mime_type
                }
            ],
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": IngredientExtraction.model_json_schema()
            },
            store=False
        )

        result = IngredientExtraction.model_validate_json(
            interaction.output_text
        )

        return result

    def generate_recipes(
        self,
        ingredients: list,
        dietary_preferences: list,
        servings: int,
        max_prep_time_minutes: int = None
    ):
        prompt = f"""
        You are an intelligent meal planning assistant.

        Available refrigerator ingredients:
        {ingredients}

        Dietary preferences:
        {dietary_preferences}

        Number of servings:
        {servings}

        Maximum preparation time:
        {max_prep_time_minutes or "No limit"} minutes.

        Instructions:
        1. Recommend up to 5 practical recipes.
        2. Prioritize recipes using available ingredients.
        3. Clearly identify ingredients that are missing.
        4. Never claim an unavailable ingredient is available.
        5. Respect the dietary preferences.
        6. Do not exceed the requested preparation time.
        7. Provide clear, step-by-step cooking instructions.
        8. If no suitable recipe can be generated, return an empty recipe list.
        9. Populate the required_ingredients field with every ingredient
        needed to prepare the recipe.

        10. For each required ingredient, provide:
            - name: Ingredient name.
            - quantity_value: Numeric quantity required.
            - quantity_unit: Standardized unit.

        11. Use standardized units:
            - g for grams
            - kg for kilograms
            - ml for millilitres
            - l for litres
            - pieces for countable ingredients.

        12. Calculate ingredient quantities according to the requested
            number of servings.

        13. Include all cooking ingredients, including oil, salt,
            spices and seasonings.

        14. Use null for quantity_value and quantity_unit if a reliable
            quantity cannot be determined.

        15. Ensure ingredient names are consistent between
            required_ingredients, ingredients_used and missing_ingredients.
        Recipe recommendation priorities:
        - Prioritize recipes that use a high proportion of the available ingredients.
        - Prefer recipes that require fewer missing ingredients.
        - Give higher priority to recipes that can be prepared almost entirely
        using the available inventory.
        - Clearly distinguish between available and missing ingredients.
        - Never classify a missing ingredient as available.
        - Avoid recipes requiring several additional ingredients.
        - Rank recipes from the best inventory match to the weakest match.
        - Consider practical combinations of ingredients rather than forcing
        every available ingredient into a recipe.

        Ingredient quantity requirements:
        - For every recipe, provide a complete list of required ingredients.
        - Include the quantity and measurement unit for each ingredient.
        - Use standard units such as g, kg, ml, l, and pieces.
        - Provide quantities appropriate for the requested number of servings.
        - Do not omit ingredients used in the cooking instructions.
        - Keep required ingredient names consistent with ingredients_used
        and missing_ingredients.
        - Populate required_ingredients with the name, quantity_value,
        and quantity_unit for every ingredient needed by the recipe.
        """

        interaction = self.client.interactions.create(
            model=GEMINI_MODEL,
            input=prompt,
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": RecipeRecommendations.model_json_schema()
            },
            store=False
        )

        return RecipeRecommendations.model_validate_json(
            interaction.output_text
        )
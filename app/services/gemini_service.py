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
        4. Use Unknown when quantity cannot be estimated.
        5. Use Unknown when condition cannot be determined.
        6. Assign a confidence score between 0 and 1.
        7. If no ingredients are identifiable, return an empty list.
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
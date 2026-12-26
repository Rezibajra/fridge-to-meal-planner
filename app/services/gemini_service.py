from google import genai
from google.genai import types

from app.config import GEMINI_API_KEY, GEMINI_MODEL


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
            input=prompt
        )

        return interaction.output_text

    def extract_ingredients(self, image_bytes: bytes, mime_type: str):

        prompt = """
        Analyze this refrigerator image and identify all visible food
        ingredients.

        Return the results in JSON format with the following structure:

        {
            "ingredients": [
                {
                    "name": "ingredient name",
                    "quantity": "estimated quantity",
                    "confidence": 0.95,
                    "condition": "Fresh/Overripe/Unclear"
                }
            ]
        }

        Instructions:
        - Identify only ingredients that are visibly present.
        - Do not invent or assume hidden ingredients.
        - If quantity cannot be estimated, return "Unknown".
        - If condition cannot be determined, return "Unknown".
        - Confidence must be a number between 0 and 1.
        - Return valid JSON only.
        """

        response = self.client.interactions.create(
            model=GEMINI_MODEL,
            input=[
                {
                    "type": "text",
                    "text": prompt
                },
                {
                    "type": "image",
                    "mime_type": mime_type,
                    "data": image_bytes
                }
            ]
        )

        return response.output_text
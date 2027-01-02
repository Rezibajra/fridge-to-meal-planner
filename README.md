# Fridge-to-Meal Planner

An AI-powered meal planning application that analyzes refrigerator images, identifies available ingredients, manages kitchen inventory, and generates personalized recipe recommendations using Google's Gemini API.

## Features

### 1. AI Ingredient Extraction
- Upload refrigerator images to identify ingredients.
- Extract ingredient names, estimated quantities, units, and conditions.
- Save detected ingredients to the database.
- Prevent duplicate ingredient records.
- Distinguish between manually added and AI-detected ingredients.

### 2. Inventory Management
- Add, view, update, and delete ingredients.
- Track ingredient quantities and measurement units.
- Deduct consumed quantities from inventory.
- Set low-stock thresholds.
- Track ingredient expiry dates.
- Retrieve low-stock and expiring ingredients.

### 3. AI Recipe Recommendations
- Generate recipes based on available ingredients.
- Customize recommendations using dietary preferences.
- Specify serving sizes and maximum preparation time.
- Identify missing ingredients.

### 4. Smart Meal Planning
- Analyze refrigerator images and synchronize detected ingredients with inventory.
- Generate recipes using saved inventory.
- Validate required ingredient quantities.
- Classify ingredients as:
  - Available
  - Missing
  - Insufficient
  - Quantity unknown
- Calculate recipe matching scores.
- Prioritize recipes with higher inventory matches.

### 5. Recipe History and Favorites
- Save generated recipes.
- Retrieve recipe history.
- View individual recipe details.
- Mark and retrieve favorite recipes.
- Delete saved recipes.
- Preserve ingredient availability details in recipe history.

## Technologies Used

- Python
- FastAPI
- SQLAlchemy
- SQLite
- Pydantic
- Google Gemini API
- Uvicorn

## Project Structure

```text
fridge-to-meal-planner/
│
├── app/
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   │
│   ├── routes/
│   │   ├── ingredients.py
│   │   ├── recipes.py
│   │   └── meal_planner.py
│   │
│   ├── schemas/
│   │   ├── ingredient.py
│   │   ├── inventory.py
│   │   └── recipe.py
│   │
│   ├── services/
│   │   └── gemini_service.py
│   │
│   └── models/
│       ├── ingredient.py
│       └── recipe.py
│
├── .env
├── .gitignore
├── requirements.txt
└── README.md
```

## Installation and Setup

### 1. Clone the Repository

```bash
git clone <repository-url>
cd fridge-to-meal-planner
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it:

**Linux/macOS:**
```bash
source venv/bin/activate
```

**Windows:**
```bash
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=your_gemini_model
```

Replace the placeholder values with your Gemini API credentials and configured model.

### 5. Run the Application

```bash
uvicorn app.main:app --reload
```

The application will be available at:

```text
http://127.0.0.1:8000
```

## API Documentation

FastAPI automatically generates interactive API documentation.

**Swagger UI:**

```text
http://127.0.0.1:8000/docs
```

**ReDoc:**

```text
http://127.0.0.1:8000/redoc
```

## API Endpoints

### Ingredients

| Method | Endpoint | Description |
|---|---|---|
| POST | `/ingredients/` | Add an ingredient |
| POST | `/ingredients/extract` | Extract ingredients from an image |
| GET | `/ingredients/` | Retrieve all ingredients |
| GET | `/ingredients/{ingredient_id}` | Retrieve an ingredient |
| PUT | `/ingredients/{ingredient_id}` | Update an ingredient |
| DELETE | `/ingredients/{ingredient_id}` | Delete an ingredient |
| POST | `/ingredients/{ingredient_id}/consume` | Deduct ingredient quantity |
| GET | `/ingredients/low-stock` | Retrieve low-stock ingredients |
| GET | `/ingredients/expiry` | Retrieve expiring ingredients |

### Recipes

| Method | Endpoint | Description |
|---|---|---|
| POST | `/recipes/recommend` | Generate recipe recommendations |
| GET | `/recipes/history` | Retrieve recipe history |
| GET | `/recipes/history/{recipe_id}` | Retrieve a recipe from history |
| DELETE | `/recipes/history/{recipe_id}` | Delete a saved recipe |
| PATCH | `/recipes/history/{recipe_id}/favorite` | Update favorite status |
| GET | `/recipes/favorites` | Retrieve favorite recipes |

### Meal Planner

| Method | Endpoint | Description |
|---|---|---|
| POST | `/meal-planner/plan` | Generate a meal plan using a refrigerator image |

## Database

The application uses SQLite with SQLAlchemy ORM for database management.

The database stores:

- Ingredient inventory
- Ingredient quantities and conditions
- Expiry dates and low-stock thresholds
- Generated recipe history
- Recipe matching scores
- Favorite recipe status

The database file is generated locally when the application initializes.

## Future Enhancements

- Frontend application.
- Automatic inventory deduction after preparing a recipe.
- Shopping list generation for missing ingredients.
- Weekly meal planning.
- Nutritional information and calorie tracking.
- User authentication and personalized profiles.

---
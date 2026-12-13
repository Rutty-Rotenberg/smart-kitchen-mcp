from pathlib import Path

DB_PATH = Path(__file__).parent / "kitchen.db"
EXPIRING_SOON_DAYS = 3

# Ingredients we assume everyone has; they don't count for or against a recipe match.
STAPLES = {"water", "salt", "pepper", "black pepper"}

# Ranking: score = match_percent + EXPIRING_BONUS * (number of expiring products the recipe uses)
EXPIRING_BONUS = 15

RECIPE_API_BASE = "https://www.themealdb.com/api/json/v1/1"
RECIPE_API_TIMEOUT = 10

# analyze_kitchen: how products are ranked for "use me first"
URGENCY_WINDOW_DAYS = 7   # products expiring within this many days get an urgency score
BULK_FACTOR = 2           # "large quantity" = at least this many times the median quantity of the same unit
BULK_BONUS = 20           # extra urgency for large quantities
URGENCY_WEIGHT = 0.25     # recipe score = match% + URGENCY_WEIGHT x (urgency of each priority product it uses)
MAX_PRIORITY_ITEMS = 5

# Tool output limits: keep results small so they don't flood the model's context
LOCATIONS = ("fridge", "freezer", "pantry")
MAX_RESULTS = 50               # default number of rows a list-returning tool gives back
MAX_INSTRUCTIONS_CHARS = 2000  # default cut for recipe instructions
MAX_SUMMARY_ITEMS = 20         # names listed inside get_expiration_summary
MAX_RESOURCE_ROWS = 200        # rows exposed by the MCP resources

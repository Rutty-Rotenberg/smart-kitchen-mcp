CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    category TEXT,
    quantity REAL NOT NULL DEFAULT 1,
    unit TEXT NOT NULL DEFAULT 'unit',
    expiration_date DATE,
    location TEXT DEFAULT 'fridge'
);

CREATE TABLE IF NOT EXISTS recipes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    external_id TEXT UNIQUE,          -- TheMealDB id, prevents importing twice
    name TEXT NOT NULL,
    category TEXT,
    area TEXT,
    instructions TEXT,
    preparation_time INTEGER          -- TheMealDB doesn't provide it, so usually NULL
);

CREATE TABLE IF NOT EXISTS recipe_ingredients (
    recipe_id INTEGER NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
    ingredient_name TEXT NOT NULL,    -- as written in the recipe
    normalized_name TEXT NOT NULL,    -- used for matching against the inventory
    measure TEXT                      -- free text, e.g. "2 tbsp"
);

CREATE INDEX IF NOT EXISTS idx_recipe_ingredients_recipe ON recipe_ingredients(recipe_id);

CREATE TABLE IF NOT EXISTS shopping_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_name TEXT NOT NULL,
    normalized_name TEXT NOT NULL,
    quantity REAL NOT NULL DEFAULT 1,
    unit TEXT NOT NULL DEFAULT 'unit',
    note TEXT,                         -- e.g. the recipe measure "1.5 cups"
    source_recipe_id INTEGER,
    is_purchased BOOLEAN NOT NULL DEFAULT 0
);

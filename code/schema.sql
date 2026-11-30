PRAGMA foreign_keys = ON;

DROP VIEW IF EXISTS v_recipe_macros_per_serving;
DROP TABLE IF EXISTS recipe_ingredients;
DROP TABLE IF EXISTS pantry_inventory;
DROP TABLE IF EXISTS recipes;
DROP TABLE IF EXISTS ingredients;
DROP TABLE IF EXISTS daily_goals;

-- 1. Master Ingredient Catalog (macros standardized per 100g)
CREATE TABLE ingredients (
    ingredient_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL,
    substitution_group TEXT,              -- e.g., 'white_rice', 'pasta'
    calories_per_100g REAL NOT NULL,
    protein_per_100g REAL NOT NULL,
    carbs_per_100g REAL NOT NULL,
    fat_per_100g REAL NOT NULL,
    fiber_per_100g REAL NOT NULL,
    contains_pork INTEGER NOT NULL DEFAULT 0,
    is_beef_or_tuna INTEGER NOT NULL DEFAULT 0
);

-- 2. Live Pantry Inventory (tracks on-hand grams & depletes when cooked)
CREATE TABLE pantry_inventory (
    ingredient_id INTEGER PRIMARY KEY,
    grams_on_hand REAL NOT NULL DEFAULT 0,
    low_stock_threshold_g REAL NOT NULL DEFAULT 100,
    last_updated DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (ingredient_id) REFERENCES ingredients(ingredient_id) ON DELETE CASCADE
);

-- 3. Recipe Catalog
CREATE TABLE recipes (
    recipe_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    meal_type TEXT NOT NULL CHECK (meal_type IN ('Breakfast', 'Lunch/Dinner', 'Snack')),
    prep_time_mins INTEGER NOT NULL,
    servings REAL NOT NULL DEFAULT 1,
    notes TEXT
);

-- 4. Recipe-to-Ingredient Junction Table (grams_required = full batch)
CREATE TABLE recipe_ingredients (
    recipe_id INTEGER NOT NULL,
    ingredient_id INTEGER NOT NULL,
    grams_required REAL NOT NULL,
    absorption_factor REAL NOT NULL DEFAULT 1.0, -- <1.0 when leftover broth isn't consumed
    PRIMARY KEY (recipe_id, ingredient_id),
    FOREIGN KEY (recipe_id) REFERENCES recipes(recipe_id) ON DELETE CASCADE,
    FOREIGN KEY (ingredient_id) REFERENCES ingredients(ingredient_id) ON DELETE RESTRICT
);

-- 5. Daily Solver Constraints
CREATE TABLE daily_goals (
    goal_id INTEGER PRIMARY KEY AUTOINCREMENT,
    target_calories REAL NOT NULL DEFAULT 1650,
    min_protein_g REAL NOT NULL DEFAULT 110,
    min_fiber_g REAL NOT NULL DEFAULT 25,
    max_beef_tuna_per_week INTEGER NOT NULL DEFAULT 2,
    allow_pork INTEGER NOT NULL DEFAULT 0
);

-- 6. Computed View for Pandas & LP Solver (Per-Serving Macros + Dietary Flags)
CREATE VIEW v_recipe_macros_per_serving AS
SELECT
    r.recipe_id,
    r.name AS recipe_name,
    r.meal_type,
    r.prep_time_mins,
    r.servings,
    ROUND(SUM((ri.grams_required * ri.absorption_factor / 100.0) * i.calories_per_100g) / r.servings, 1) AS calories,
    ROUND(SUM((ri.grams_required * ri.absorption_factor / 100.0) * i.protein_per_100g) / r.servings, 1) AS protein_g,
    ROUND(SUM((ri.grams_required * ri.absorption_factor / 100.0) * i.carbs_per_100g) / r.servings, 1) AS carbs_g,
    ROUND(SUM((ri.grams_required * ri.absorption_factor / 100.0) * i.fat_per_100g) / r.servings, 1) AS fat_g,
    ROUND(SUM((ri.grams_required * ri.absorption_factor / 100.0) * i.fiber_per_100g) / r.servings, 1) AS fiber_g,
    MAX(i.contains_pork) AS contains_pork,
    MAX(i.is_beef_or_tuna) AS is_beef_or_tuna
FROM recipes r
JOIN recipe_ingredients ri ON r.recipe_id = ri.recipe_id
JOIN ingredients i ON ri.ingredient_id = i.ingredient_id
GROUP BY r.recipe_id;
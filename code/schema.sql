PRAGMA foreign_keys = ON;

-- 1. INGREDIENTS TABLE
CREATE TABLE IF NOT EXISTS ingredients (
    ingredient_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    category TEXT,
    substitution_group TEXT DEFAULT NULL,
    calories_per_100g REAL NOT NULL,
    protein_per_100g REAL NOT NULL,
    carbs_per_100g REAL NOT NULL,
    fat_per_100g REAL NOT NULL,
    fiber_per_100g REAL NOT NULL,
    contains_pork INTEGER DEFAULT 0,
    unit_label TEXT NOT NULL DEFAULT 'pack',
    grams_per_unit REAL NOT NULL DEFAULT 100.0
);

-- 2. PANTRY INVENTORY TABLE
CREATE TABLE IF NOT EXISTS pantry_inventory (
    ingredient_id INTEGER PRIMARY KEY,
    grams_on_hand REAL NOT NULL DEFAULT 0,
    low_stock_threshold_g REAL NOT NULL DEFAULT 100.0,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (ingredient_id) REFERENCES ingredients(ingredient_id)
);

-- 3. RECIPES TABLE
CREATE TABLE IF NOT EXISTS recipes (
    recipe_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    meal_type TEXT NOT NULL,
    prep_time_mins INTEGER,
    servings REAL NOT NULL DEFAULT 1,
    notes TEXT
);

-- 4. RECIPE INGREDIENTS TABLE
CREATE TABLE IF NOT EXISTS recipe_ingredients (
    recipe_id INTEGER NOT NULL,
    ingredient_id INTEGER NOT NULL,
    grams_required REAL NOT NULL,
    absorption_factor REAL NOT NULL DEFAULT 1.0,
    PRIMARY KEY (recipe_id, ingredient_id),
    FOREIGN KEY (recipe_id) REFERENCES recipes(recipe_id),
    FOREIGN KEY (ingredient_id) REFERENCES ingredients(ingredient_id)
);

-- 5. DAILY GOALS TABLE
CREATE TABLE IF NOT EXISTS daily_goals (
    goal_id INTEGER PRIMARY KEY AUTOINCREMENT,
    target_calories REAL NOT NULL,
    min_protein_g REAL NOT NULL,
    min_fiber_g REAL NOT NULL,
    allow_pork INTEGER NOT NULL DEFAULT 0
);

-- 6. MEAL LOG TABLE
CREATE TABLE IF NOT EXISTS meal_log (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    recipe_id INTEGER NOT NULL,
    servings REAL NOT NULL,
    cooked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (recipe_id) REFERENCES recipes(recipe_id)
);

-- AUTO-CALCULATING MACRO VIEW
CREATE VIEW IF NOT EXISTS v_recipe_macros_per_serving AS
SELECT
    r.recipe_id,
    r.name AS recipe_name,
    r.meal_type,
    r.servings,
    MAX(i.contains_pork) AS contains_pork,
    ROUND(SUM((ri.grams_required * ri.absorption_factor / 100.0) * i.calories_per_100g) / r.servings, 1) AS calories,
    ROUND(SUM((ri.grams_required * ri.absorption_factor / 100.0) * i.protein_per_100g) / r.servings, 1) AS protein_g,
    ROUND(SUM((ri.grams_required * ri.absorption_factor / 100.0) * i.carbs_per_100g) / r.servings, 1) AS carbs_g,
    ROUND(SUM((ri.grams_required * ri.absorption_factor / 100.0) * i.fat_per_100g) / r.servings, 1) AS fat_g,
    ROUND(SUM((ri.grams_required * ri.absorption_factor / 100.0) * i.fiber_per_100g) / r.servings, 1) AS fiber_g
FROM recipes r
JOIN recipe_ingredients ri ON r.recipe_id = ri.recipe_id
JOIN ingredients i ON ri.ingredient_id = i.ingredient_id
GROUP BY r.recipe_id;
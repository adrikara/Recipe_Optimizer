import sqlite3
from pathlib import Path
import pandas as pd
import pulp

# Locate the SQLite database file in the same folder as this script
DB_PATH = Path(__file__).resolve().parent / "recipe_optimizer.db"


def get_connection():
    """Open a connection to the SQLite database with foreign keys enabled."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def get_recent_main_ids(conn, limit=2):
    """
    Look up the most recently cooked Lunch/Dinner recipes from meal_log.
    Used when rotate_menu=True so you get fresh mains for your next 4-5 day batch.
    """
    rows = conn.execute(
        """
        SELECT DISTINCT ml.recipe_id
        FROM meal_log ml
        JOIN recipes r ON ml.recipe_id = r.recipe_id
        WHERE r.meal_type = 'Lunch/Dinner'
        ORDER BY ml.cooked_at DESC, ml.log_id DESC
        LIMIT ?;
        """,
        (limit,),
    ).fetchall()
    return [r[0] for r in rows]


def optimize_daily_plan(batch_days=4, rotate_menu=False):
    """
    Build an optimal daily meal plan that you will repeat for `batch_days` (e.g., 4 or 5 days).
    - Checks that you have enough pantry stock for the FULL batch (including shared ingredients).
    - Hits your daily calorie, protein, and fiber targets.
    - If rotate_menu=True, skips the Lunch/Dinner mains from your last logged batch.
    """
    conn = get_connection()

    # 1. Load your daily nutrition goals (calories, protein, fiber, pork rule)
    goals = pd.read_sql_query("SELECT * FROM daily_goals LIMIT 1;", conn).iloc[0]

    # 2. Load per-serving macros for every recipe from our SQL view
    df = pd.read_sql_query("SELECT * FROM v_recipe_macros_per_serving;", conn)

    # 3. Load how many grams of each ingredient are needed per 1 serving of each recipe
    req_df = pd.read_sql_query(
        """
        SELECT
            ri.recipe_id,
            ri.ingredient_id,
            ri.grams_required / r.servings AS grams_per_serving,
            i.substitution_group
        FROM recipe_ingredients ri
        JOIN recipes r ON ri.recipe_id = r.recipe_id
        JOIN ingredients i ON ri.ingredient_id = i.ingredient_id;
        """,
        conn,
    )

    # 4. Load how many grams of each ingredient you currently have in your pantry
    pantry_df = pd.read_sql_query(
        """
        SELECT
            p.ingredient_id,
            p.grams_on_hand,
            i.substitution_group
        FROM pantry_inventory p
        JOIN ingredients i ON p.ingredient_id = i.ingredient_id;
        """,
        conn,
    )

    # If rotating the menu, grab the last 2 Lunch/Dinner recipes to skip
    recent_mains = get_recent_main_ids(conn) if rotate_menu else []
    conn.close()

    # 5. Filter out pork (if disallowed) and recently cooked mains (if rotating)
    if goals["allow_pork"] == 0:
        df = df[df["contains_pork"] == 0]
    if rotate_menu and recent_mains:
        df = df[~df["recipe_id"].isin(recent_mains)]
    df = df.reset_index(drop=True)

    # ==========================================
    # BUILD THE OPTIMIZATION MODEL (PuLP 4)
    # ==========================================
    prob = pulp.LpProblem("Batch_Macro_Optimizer", pulp.LpMinimize)

    # Decision variables: 1 if we pick a recipe for our daily plan, 0 if we skip it
    x = {
        row["recipe_id"]: prob.add_variable(f"recipe_{row['recipe_id']}", 0, 1, pulp.LpBinary)
        for _, row in df.iterrows()
    }

    # Helper variables to measure how far over or under 1,650 calories the plan is
    cal_over = prob.add_variable("cal_over", 0, None, pulp.LpContinuous)
    cal_under = prob.add_variable("cal_under", 0, None, pulp.LpContinuous)

    # Formulas for total daily calories, protein, and fiber of the chosen recipes
    total_cal = pulp.lpSum(row["calories"] * x[row["recipe_id"]] for _, row in df.iterrows())
    total_pro = pulp.lpSum(row["protein_g"] * x[row["recipe_id"]] for _, row in df.iterrows())
    total_fib = pulp.lpSum(row["fiber_g"] * x[row["recipe_id"]] for _, row in df.iterrows())

    # OBJECTIVE: Minimize the gap between total daily calories and 1,650
    prob += cal_over + cal_under, "Minimize_Calorie_Deviation"

    # NUTRITION CONSTRAINTS: Hit calorie target as closely as possible, and meet min protein & fiber
    prob += total_cal - cal_over + cal_under == goals["target_calories"], "Calorie_Target"
    prob += total_pro >= goals["min_protein_g"], "Min_Protein"
    prob += total_fib >= goals["min_fiber_g"], "Min_Fiber"

    # MEAL STRUCTURE CONSTRAINTS: 1 breakfast, 2 mains (lunch/dinner), and 1 to 3 snacks per day
    breakfasts = df[df["meal_type"] == "Breakfast"]["recipe_id"].tolist()
    mains = df[df["meal_type"] == "Lunch/Dinner"]["recipe_id"].tolist()
    snacks = df[df["meal_type"] == "Snack"]["recipe_id"].tolist()

    prob += pulp.lpSum(x[i] for i in breakfasts) == 1, "One_Breakfast"
    prob += pulp.lpSum(x[i] for i in mains) == 2, "Two_Mains"
    prob += pulp.lpSum(x[i] for i in snacks) >= 1, "At_Least_One_Snack"
    prob += pulp.lpSum(x[i] for i in snacks) <= 3, "At_Most_Three_Snacks"

    # ==========================================
    # FULL-BATCH PANTRY STOCK CONSTRAINTS
    # Makes sure total grams used across all chosen recipes * batch_days <= stock on hand
    # ==========================================
    valid_req = req_df[req_df["recipe_id"].isin(x.keys())]

    # Case A: Regular ingredients (no swappable group)
    standalone_pantry = pantry_df[pantry_df["substitution_group"].isna()]
    for _, p_row in standalone_pantry.iterrows():
        ing_id = p_row["ingredient_id"]
        sub_req = valid_req[valid_req["ingredient_id"] == ing_id]
        if not sub_req.empty:
            usage = pulp.lpSum(
                r["grams_per_serving"] * batch_days * x[r["recipe_id"]]
                for _, r in sub_req.iterrows()
            )
            prob += usage <= p_row["grams_on_hand"], f"Stock_Ing_{ing_id}"

    # Case B: Swappable ingredient groups (e.g., combine all white rice or all pasta stock)
    group_stock = (
        pantry_df.dropna(subset=["substitution_group"])
        .groupby("substitution_group")["grams_on_hand"]
        .sum()
    )
    for grp, total_grams in group_stock.items():
        grp_req = valid_req[valid_req["substitution_group"] == grp]
        if not grp_req.empty:
            usage = pulp.lpSum(
                r["grams_per_serving"] * batch_days * x[r["recipe_id"]]
                for _, r in grp_req.iterrows()
            )
            prob += usage <= total_grams, f"Stock_Group_{grp}"

    # Run the math solver silently (msg=False hides verbose solver logs)
    stats = prob.solve(pulp.PULP_CBC_CMD(msg=False))

    # If no feasible meal plan exists with current pantry stock, let the user know
    if stats.status_str != "Optimal":
        print(
            f"Solver status: {stats.status_str} "
            f"(not enough pantry stock for a {batch_days}-day batch, or try rotate_menu=False)"
        )
        return None

    # Collect all recipes where the solver chose x = 1
    selected_ids = [
        rid for rid, var in x.items()
        if pulp.value(var) is not None and pulp.value(var) > 0.5
    ]

    # Return a clean table of the selected daily meal plan
    plan = df[df["recipe_id"].isin(selected_ids)][
        ["recipe_id", "meal_type", "recipe_name", "calories", "protein_g", "carbs_g", "fat_g", "fiber_g"]
    ].sort_values(by="meal_type")

    return plan


def log_cooked_meal(recipe_id, servings_cooked=4):
    """
    When you cook a batch of a recipe:
    1. Subtract the exact grams used from pantry_inventory (using a swappable substitute if needed).
    2. Save a record in meal_log so we know what you cooked recently.
    """
    conn = get_connection()
    cur = conn.cursor()

    # Find every ingredient needed for this recipe and scale by servings_cooked
    rows = cur.execute(
        """
        SELECT ri.ingredient_id, i.name, (ri.grams_required / r.servings) * ? AS grams_used,
               i.substitution_group, p.grams_on_hand
        FROM recipe_ingredients ri
        JOIN recipes r ON ri.recipe_id = r.recipe_id
        JOIN ingredients i ON ri.ingredient_id = i.ingredient_id
        JOIN pantry_inventory p ON ri.ingredient_id = p.ingredient_id
        WHERE ri.recipe_id = ?;
        """,
        (servings_cooked, recipe_id),
    ).fetchall()

    for ing_id, name, grams_used, sub_group, on_hand in rows:
        target_id = ing_id

        # If the main ingredient is low, check if a swappable ingredient in the same group has enough
        if on_hand < grams_used and sub_group:
            alt = cur.execute(
                """
                SELECT i.ingredient_id FROM ingredients i
                JOIN pantry_inventory p ON i.ingredient_id = p.ingredient_id
                WHERE i.substitution_group = ? AND p.grams_on_hand >= ?
                LIMIT 1;
                """,
                (sub_group, grams_used),
            ).fetchone()
            if alt:
                target_id = alt[0]

        # Subtract used grams from pantry (never letting stock drop below 0)
        cur.execute(
            """
            UPDATE pantry_inventory
            SET grams_on_hand = MAX(0, ROUND(grams_on_hand - ?, 1)),
                last_updated = CURRENT_TIMESTAMP
            WHERE ingredient_id = ?;
            """,
            (grams_used, target_id),
        )

    # Record the cooked batch in meal_log
    cur.execute(
        "INSERT INTO meal_log (recipe_id, servings) VALUES (?, ?);",
        (recipe_id, servings_cooked),
    )

    conn.commit()
    conn.close()
    print(f"Logged and depleted pantry stock for recipe_id={recipe_id} ({servings_cooked} serving(s)).")


# ==========================================
# TEST RUN
# Runs when you execute `python code/optimizer.py` directly in the terminal
# ==========================================
if __name__ == "__main__":
    batch_days = 4
    plan = optimize_daily_plan(batch_days=batch_days, rotate_menu=False)

    if plan is not None:
        print(f"\n=== OPTIMAL {batch_days}-DAY MEAL PREP PLAN (PER DAY) ===")
        print(plan.to_string(index=False))
        print("\n=== DAILY TOTALS ===")
        print(
            f"Calories: {plan['calories'].sum():.1f} kcal | "
            f"Protein: {plan['protein_g'].sum():.1f}g | "
            f"Carbs: {plan['carbs_g'].sum():.1f}g | "
            f"Fat: {plan['fat_g'].sum():.1f}g | "
            f"Fiber: {plan['fiber_g'].sum():.1f}g"
        )
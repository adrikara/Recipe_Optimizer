import sqlite3
from pathlib import Path
import pandas as pd
import pulp

DB_PATH = Path(__file__).resolve().parent / "recipe_optimizer.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def get_available_recipes(conn):
    """Return recipes you have enough pantry stock to make (1 serving), honoring substitution_groups."""
    recipes_df = pd.read_sql_query("SELECT * FROM v_recipe_macros_per_serving;", conn)
    req_df = pd.read_sql_query(
        """
        SELECT
            ri.recipe_id,
            ri.ingredient_id,
            ri.grams_required / r.servings AS grams_per_serving,
            i.substitution_group,
            p.grams_on_hand
        FROM recipe_ingredients ri
        JOIN recipes r ON ri.recipe_id = r.recipe_id
        JOIN ingredients i ON ri.ingredient_id = i.ingredient_id
        JOIN pantry_inventory p ON ri.ingredient_id = p.ingredient_id;
        """,
        conn,
    )

    # Total stock per substitution_group (e.g., basmati + jasmine = total white_rice)
    group_stock = (
        req_df.dropna(subset=["substitution_group"])
        .drop_duplicates(subset=["ingredient_id"])
        .groupby("substitution_group")["grams_on_hand"]
        .sum()
        .to_dict()
    )

    def can_make(row):
        if row["grams_on_hand"] >= row["grams_per_serving"]:
            return True
        grp = row["substitution_group"]
        if pd.notna(grp) and group_stock.get(grp, 0) >= row["grams_per_serving"]:
            return True
        return False

    req_df["in_stock"] = req_df.apply(can_make, axis=1)
    available_ids = req_df.groupby("recipe_id")["in_stock"].all()
    available_ids = available_ids[available_ids].index.tolist()

    return recipes_df[recipes_df["recipe_id"].isin(available_ids)].reset_index(drop=True)


def optimize_daily_plan(allow_beef_tuna=True):
    """Solve for an optimal daily meal plan minimizing calorie deviation from target."""
    conn = get_connection()
    goals = pd.read_sql_query("SELECT * FROM daily_goals LIMIT 1;", conn).iloc[0]
    df = get_available_recipes(conn)
    conn.close()

    # Dietary filters
    if goals["allow_pork"] == 0:
        df = df[df["contains_pork"] == 0]
    if not allow_beef_tuna:
        df = df[df["is_beef_or_tuna"] == 0]
    df = df.reset_index(drop=True)

    # Build ILP model (PuLP 4 syntax)
    prob = pulp.LpProblem("Daily_Macro_Optimizer", pulp.LpMinimize)

    # Decision variable: binary (0 or 1 serving of each recipe per day)
    x = {
        row["recipe_id"]: prob.add_variable(f"recipe_{row['recipe_id']}", 0, 1, pulp.LpBinary)
        for _, row in df.iterrows()
    }

    # Auxiliary variables to minimize |Total Calories - Target Calories|
    cal_over = prob.add_variable("cal_over", 0, None, pulp.LpContinuous)
    cal_under = prob.add_variable("cal_under", 0, None, pulp.LpContinuous)

    total_cal = pulp.lpSum(row["calories"] * x[row["recipe_id"]] for _, row in df.iterrows())
    total_pro = pulp.lpSum(row["protein_g"] * x[row["recipe_id"]] for _, row in df.iterrows())
    total_fib = pulp.lpSum(row["fiber_g"] * x[row["recipe_id"]] for _, row in df.iterrows())

    # Objective: get as close to 1,650 calories as possible
    prob += cal_over + cal_under, "Minimize_Calorie_Deviation"

    # Macro constraints
    prob += total_cal - cal_over + cal_under == goals["target_calories"], "Calorie_Target"
    prob += total_pro >= goals["min_protein_g"], "Min_Protein"
    prob += total_fib >= goals["min_fiber_g"], "Min_Fiber"

    # Realistic meal-structure constraints
    breakfasts = df[df["meal_type"] == "Breakfast"]["recipe_id"].tolist()
    mains = df[df["meal_type"] == "Lunch/Dinner"]["recipe_id"].tolist()
    snacks = df[df["meal_type"] == "Snack"]["recipe_id"].tolist()

    prob += pulp.lpSum(x[i] for i in breakfasts) == 1, "One_Breakfast"
    prob += pulp.lpSum(x[i] for i in mains) == 2, "Two_Mains"
    prob += pulp.lpSum(x[i] for i in snacks) >= 1, "At_Least_One_Snack"
    prob += pulp.lpSum(x[i] for i in snacks) <= 3, "At_Most_Three_Snacks"

    # Solve silently using COIN_CMD
    stats = prob.solve(pulp.COIN_CMD(msg=False))

    if stats.status_str != "Optimal":
        print(f"Solver status: {stats.status_str} (check pantry stock or relax constraints)")
        return None

    selected_ids = [
        rid for rid, var in x.items()
        if pulp.value(var) is not None and pulp.value(var) > 0.5
    ]
    plan = df[df["recipe_id"].isin(selected_ids)][
        ["recipe_id", "meal_type", "recipe_name", "calories", "protein_g", "carbs_g", "fat_g", "fiber_g"]
    ].sort_values(by="meal_type")

    return plan


def log_cooked_meal(recipe_id, servings_cooked=1):
    """Deduct full ingredient grams from pantry_inventory when a meal is cooked."""
    conn = get_connection()
    cur = conn.cursor()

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
        # Fallback to an in-stock item in the same substitution_group if primary is short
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

        cur.execute(
            """
            UPDATE pantry_inventory
            SET grams_on_hand = MAX(0, ROUND(grams_on_hand - ?, 1)),
                last_updated = CURRENT_TIMESTAMP
            WHERE ingredient_id = ?;
            """,
            (grams_used, target_id),
        )

    conn.commit()
    conn.close()
    print(f"Depleted pantry stock for recipe_id={recipe_id} ({servings_cooked} serving(s)).")


if __name__ == "__main__":
    plan = optimize_daily_plan()
    if plan is not None:
        print("\n=== OPTIMAL DAILY MEAL PLAN ===")
        print(plan.to_string(index=False))
        print("\n=== DAILY TOTALS ===")
        print(
            f"Calories: {plan['calories'].sum():.1f} kcal | "
            f"Protein: {plan['protein_g'].sum():.1f}g | "
            f"Carbs: {plan['carbs_g'].sum():.1f}g | "
            f"Fat: {plan['fat_g'].sum():.1f}g | "
            f"Fiber: {plan['fiber_g'].sum():.1f}g"
        )
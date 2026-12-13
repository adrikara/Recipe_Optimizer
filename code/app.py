import json
import sqlite3
from pathlib import Path
import streamlit as st
import pandas as pd
import altair as alt
from google import genai
from google.genai import types
from optimizer import get_connection, optimize_daily_plan, log_cooked_meal

st.set_page_config(
    page_title="Macro & Pantry Optimizer",
    page_icon="🥗",
    layout="wide",
)

# ==========================================
# SAFE ONE-TIME DATABASE INITIALIZATION
# ==========================================
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "recipe_optimizer.db"


@st.cache_resource
def init_db_once():
    needs_init = not DB_PATH.exists()
    if not needs_init:
        conn = sqlite3.connect(DB_PATH)
        try:
            count = conn.execute("SELECT COUNT(*) FROM ingredients;").fetchone()[0]
            needs_init = (count == 0)
        except sqlite3.OperationalError:
            needs_init = True
        finally:
            conn.close()

    if needs_init:
        if DB_PATH.exists():
            DB_PATH.unlink()
        conn = sqlite3.connect(DB_PATH)
        conn.executescript((BASE_DIR / "schema.sql").read_text(encoding="utf-8"))
        conn.executescript((BASE_DIR / "seed.sql").read_text(encoding="utf-8"))
        conn.commit()
        conn.close()


init_db_once()


# ==========================================
# HELPER: CUTE FOOD ICONS & STOCK BADGES
# ==========================================
def get_food_icon(name: str, category: str = "") -> str:
    n = name.lower()
    keyword_icons = {
        "shrimp": "🍤", "salmon": "🐟", "beef": "🥩", "tofu": "🧊",
        "egg": "🥚", "pepperoni": "🍕", "cheese": "🧀", "yogurt": "🥣",
        "milk": "🥛", "butter": "🧈", "broccoli": "🥦", "spinach": "🥬",
        "kale": "🥬", "lettuce": "🥬", "tomato": "🍅", "carrot": "🥕",
        "cucumber": "🥒", "pickle": "🥒", "garlic": "🧄", "onion": "🧅",
        "ginger": "🫚", "lime": "🍋‍🟩", "mango": "🥭", "pineapple": "🍍",
        "apple": "🍎", "pomegranate": "🫐", "corn": "🌽", "pepper": "🌶️",
        "chili": "🌶️", "buldak": "🌶️", "rice": "🍚", "pasta": "🍝",
        "noodle": "🍜", "ramen": "🍜", "potato": "🥔", "flour": "🌾",
        "lentil": "🫘", "edamame": "🫛", "chickpea": "🫘", "popcorn": "🍿",
        "ice cream": "🍨", "honey": "🍯", "tea": "🍵", "pancake": "🥞",
        "waffle": "🧇", "biscuit": "🥐", "salad": "🥗",
    }
    for key, icon in keyword_icons.items():
        if key in n:
            return icon

    category_icons = {
        "Protein": "🍗", "Produce": "🥦", "Dairy": "🥛",
        "Carb/Grain": "🍚", "Pantry/Sauce": "🫙", "Snack": "🥨",
    }
    return category_icons.get(category, "🍽️")


def format_stock_badge(units: float, unit_label: str, grams: float) -> str:
    if grams <= 0:
        return "🔴 Empty (0g)"
    u_str = f"{int(round(units))}" if abs(units - round(units)) < 0.05 else f"{units:.1f}"
    return f"**{u_str} {unit_label}** • {grams:.0f}g"


# ==========================================
# DATABASE HELPERS
# ==========================================
def load_goals():
    conn = get_connection()
    goals = pd.read_sql_query("SELECT * FROM daily_goals LIMIT 1;", conn).iloc[0]
    conn.close()
    return goals


def load_pantry():
    conn = get_connection()
    df = pd.read_sql_query(
        """
        SELECT
            i.ingredient_id,
            i.name,
            i.category,
            i.substitution_group,
            i.unit_label,
            i.grams_per_unit,
            p.grams_on_hand,
            p.low_stock_threshold_g
        FROM ingredients i
        JOIN pantry_inventory p ON i.ingredient_id = p.ingredient_id
        ORDER BY i.category, i.name;
        """,
        conn,
    )
    conn.close()
    df["units_on_hand"] = (df["grams_on_hand"] / df["grams_per_unit"]).round(2)
    return df


def load_all_recipes():
    conn = get_connection()
    df = pd.read_sql_query(
        """
        SELECT v.*, r.prep_time_mins, r.notes
        FROM v_recipe_macros_per_serving v
        JOIN recipes r ON v.recipe_id = r.recipe_id
        ORDER BY v.meal_type, v.recipe_name;
        """,
        conn,
    )
    conn.close()
    return df


def load_meal_log():
    conn = get_connection()
    df = pd.read_sql_query(
        """
        SELECT
            ml.cooked_at AS Date,
            r.name AS Recipe,
            r.meal_type AS Type,
            ml.servings AS Servings
        FROM meal_log ml
        JOIN recipes r ON ml.recipe_id = r.recipe_id
        ORDER BY ml.cooked_at DESC, ml.log_id DESC
        LIMIT 20;
        """,
        conn,
    )
    conn.close()
    return df


def delete_recipe(recipe_id: int):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM meal_log WHERE recipe_id = ?;", (recipe_id,))
    cur.execute("DELETE FROM recipe_ingredients WHERE recipe_id = ?;", (recipe_id,))
    cur.execute("DELETE FROM recipes WHERE recipe_id = ?;", (recipe_id,))
    conn.commit()
    conn.close()


def adjust_pantry_by_unit(ingredient_id: int, delta_grams: float, name: str, unit_label: str):
    conn = get_connection()
    conn.execute(
        """
        UPDATE pantry_inventory
        SET grams_on_hand = MAX(0.0, ROUND(grams_on_hand + ?, 1)),
            last_updated = CURRENT_TIMESTAMP
        WHERE ingredient_id = ?;
        """,
        (delta_grams, ingredient_id),
    )
    conn.commit()
    conn.close()
    action = f"Added 1 {unit_label} of" if delta_grams > 0 else f"Removed 1 {unit_label} of"
    icon = "🛒" if delta_grams > 0 else "➖"
    st.session_state["flash_msg"] = (f"{action} {name}!", icon)


def empty_pantry_item(ingredient_id: int, name: str):
    conn = get_connection()
    conn.execute(
        """
        UPDATE pantry_inventory
        SET grams_on_hand = 0.0, last_updated = CURRENT_TIMESTAMP
        WHERE ingredient_id = ?;
        """,
        (ingredient_id,),
    )
    conn.commit()
    conn.close()
    st.session_state["flash_msg"] = (f"Marked {name} as empty (0g).", "🗑️")


def restock_all_low_items(low_df: pd.DataFrame):
    conn = get_connection()
    cur = conn.cursor()
    for _, item in low_df.iterrows():
        ing_id = int(item["ingredient_id"])
        g_per_u = float(item["grams_per_unit"])
        cur.execute(
            """
            UPDATE pantry_inventory
            SET grams_on_hand = ROUND(grams_on_hand + ?, 1),
                last_updated = CURRENT_TIMESTAMP
            WHERE ingredient_id = ?;
            """,
            (g_per_u, ing_id),
        )
    conn.commit()
    conn.close()
    st.session_state["flash_msg"] = (f"Restocked {len(low_df)} low-stock item(s) (+1 each)!", "🛒")


# ==========================================
# AI RECIPE PARSER (GEMINI API)
# ==========================================
def parse_recipe_with_ai(recipe_text: str, existing_ingredients: list[str]) -> dict:
    api_key = st.secrets.get("GEMINI_API_KEY", "")
    if not api_key:
        raise ValueError("Missing GEMINI_API_KEY in .streamlit/secrets.toml")

    client = genai.Client(api_key=api_key)

    prompt = f"""
You are a nutrition & recipe parser for a meal-prep SQLite database.
Convert the user's recipe text or description into a single JSON object.

Existing ingredients already in the database:
{json.dumps(existing_ingredients)}

Rules:
1. Reuse the EXACT name from the existing ingredients list whenever an ingredient matches (e.g., use "Extra-Firm Tofu" instead of "tofu").
2. Convert all ingredient quantities into full-batch grams (`grams_required`).
3. `meal_type` MUST be exactly one of: "Breakfast", "Lunch/Dinner", "Snack".
4. `absorption_factor` is 1.0 for normal ingredients, or 0.25 for leftover soup/ramen broth.
5. For any ingredient NOT in the existing list, set `is_new` to true and provide realistic USDA per-100g macros, a grocery `category` ("Protein", "Produce", "Dairy", "Carb/Grain", "Pantry/Sauce", or "Snack"), and a grocery package `unit_label` (e.g., "bag", "box", "jar", "pack") with `grams_per_unit`.
6. Never include pork ingredients.

Return ONLY valid JSON matching this exact structure:
{{
  "name": "Recipe Name",
  "meal_type": "Lunch/Dinner",
  "prep_time_mins": 20,
  "servings": 4,
  "notes": "Short cooking note",
  "ingredients": [
    {{
      "name": "Exact Existing Name or New Name",
      "grams_required": 400.0,
      "absorption_factor": 1.0,
      "is_new": false,
      "category": "Protein",
      "calories_per_100g": 100.0,
      "protein_per_100g": 10.0,
      "carbs_per_100g": 5.0,
      "fat_per_100g": 3.0,
      "fiber_per_100g": 1.0,
      "unit_label": "pack",
      "grams_per_unit": 454.0
    }}
  ]
}}

User recipe input:
{recipe_text}
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.2,
        ),
    )
    return json.loads(response.text)


# ==========================================
# APP HEADER & FLASH POP-UPS
# ==========================================
st.title("🥗 Macro & Pantry Optimizer")
goals = load_goals()

if "flash_msg" in st.session_state:
    msg, icon = st.session_state.pop("flash_msg")
    st.toast(msg, icon=icon)

tab_plan, tab_pantry, tab_add, tab_recipes, tab_charts = st.tabs(
    ["📋 Meal Plan", "🧺 Pantry", "➕ Add Recipe", "📖 Recipes", "📊 Charts"]
)


# ==========================================
# TAB 1: MEAL PLAN GENERATOR (3-COLUMN LAYOUT)
# ==========================================
with tab_plan:
    st.subheader("Batch Meal-Prep Planner")

    c_ctrl1, c_ctrl2, c_ctrl3 = st.columns([1.2, 1.2, 2])
    with c_ctrl1:
        batch_days = st.radio("Batch Length (Days)", options=[4, 5], horizontal=True)
    with c_ctrl2:
        rotate_menu = st.toggle(
            "Rotate Menu",
            value=False,
            help="Skip the Lunch/Dinner mains from your last logged batch.",
        )
    with c_ctrl3:
        st.write("")
        if st.button("✨ Generate Optimal Plan", type="primary", width="stretch"):
            prev_plan = st.session_state.get("current_plan")
            prev_ids = set(prev_plan["recipe_id"].tolist()) if prev_plan is not None else set()

            plan = optimize_daily_plan(batch_days=batch_days, rotate_menu=rotate_menu)
            st.session_state["current_plan"] = plan
            st.session_state["current_batch_days"] = batch_days
            st.session_state["plan_attempted"] = True

            if plan is None:
                st.toast("Not enough pantry stock for a full batch!", icon="⚠️")
            else:
                new_ids = set(plan["recipe_id"].tolist())
                if prev_ids and new_ids != prev_ids:
                    st.toast("Menu switched to a new optimal plan!", icon="✨")
                elif not prev_ids:
                    st.toast(f"Generated optimal {batch_days}-day plan!", icon="✨")
                else:
                    st.toast("Same optimal menu (best macro fit for current stock).", icon="✅")

    plan = st.session_state.get("current_plan")
    active_days = st.session_state.get("current_batch_days", batch_days)

    if plan is None:
        if st.session_state.get("plan_attempted"):
            st.error(
                f"⚠️ **Not enough pantry stock** to build a valid **{active_days}-day** meal plan! "
                "Restock low items in the **🧺 Pantry** tab (or try turning off **Rotate Menu**)."
            )
        else:
            st.info("Tap **Generate Optimal Plan** to build a menu from your current pantry stock.")
    else:
        tot_cal = plan["calories"].sum()
        tot_pro = plan["protein_g"].sum()
        tot_fib = plan["fiber_g"].sum()
        tot_carb = plan["carbs_g"].sum()
        tot_fat = plan["fat_g"].sum()

        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Calories", f"{tot_cal:.0f} kcal", f"Target: {goals['target_calories']:.0f}")
        m2.metric("Protein", f"{tot_pro:.1f} g", f"Min: {goals['min_protein_g']:.0f} g")
        m3.metric("Fiber", f"{tot_fib:.1f} g", f"Min: {goals['min_fiber_g']:.0f} g")
        m4.metric("Carbs", f"{tot_carb:.1f} g")
        m5.metric("Fat", f"{tot_fat:.1f} g")

        st.divider()

        col_b, col_ld, col_s = st.columns(3)
        sections = [
            (col_b, "🍳 Breakfast", "Breakfast"),
            (col_ld, "🍲 Lunch / Dinner", "Lunch/Dinner"),
            (col_s, "🥨 Snacks", "Snack"),
        ]

        for col, heading, m_type in sections:
            with col:
                st.markdown(f"#### {heading}")
                sub_df = plan[plan["meal_type"] == m_type]
                if sub_df.empty:
                    st.caption("None selected")
                for _, row in sub_df.iterrows():
                    icon = get_food_icon(row["recipe_name"])
                    with st.container(border=True):
                        st.markdown(f"**{icon} {row['recipe_name']}**")
                        st.caption(
                            f"{row['calories']:.0f} kcal • "
                            f"{row['protein_g']:.1f}g P • {row['fiber_g']:.1f}g F"
                        )
                        if st.button(
                            f"🔥 Cook {active_days}d Batch",
                            key=f"cook_{row['recipe_id']}",
                            width="stretch",
                        ):
                            log_cooked_meal(int(row["recipe_id"]), servings_cooked=active_days)
                            st.session_state["flash_msg"] = (
                                f"Cooked {active_days}d of {row['recipe_name']}! Pantry stock depleted.",
                                "✅",
                            )
                            st.rerun()


# ==========================================
# TAB 2: PANTRY INVENTORY (INTUITIVE BUTTONS)
# ==========================================
with tab_pantry:
    st.subheader("Live Pantry Stock")
    st.caption("Tap **+1** when you buy a package, **−1** when you finish one, or **0** to mark empty. Cooking deducts exact grams automatically.")
    pantry_df = load_pantry()

    low_stock = pantry_df[pantry_df["units_on_hand"] < 1.0]
    if not low_stock.empty:
        item_word = "item" if len(low_stock) == 1 else "items"
        with st.expander(f"⚠️ Low Stock Alerts ({len(low_stock)} {item_word})", expanded=True):
            for _, item in low_stock.iterrows():
                icon = get_food_icon(item["name"], item["category"])
                ing_id = int(item["ingredient_id"])
                g_per_u = float(item["grams_per_unit"])
                lc1, lc2 = st.columns([4, 1])
                with lc1:
                    badge = format_stock_badge(item["units_on_hand"], item["unit_label"], item["grams_on_hand"])
                    st.markdown(f"{icon} **{item['name']}** — {badge}")
                with lc2:
                    if st.button("+1", key=f"low_restock_{ing_id}", width="stretch"):
                        adjust_pantry_by_unit(ing_id, g_per_u, item["name"], item["unit_label"])
                        st.rerun()

            if st.button("🛒 Restock All Low Items (+1 each)", type="primary", width="stretch"):
                restock_all_low_items(low_stock)
                st.rerun()

    search = st.text_input("🔍 Search ingredients", placeholder="e.g., popcorn, pasta, tofu...")
    filtered_pantry = (
        pantry_df[pantry_df["name"].str.contains(search, case=False, na=False)]
        if search
        else pantry_df
    )

    categories = filtered_pantry["category"].dropna().unique().tolist()

    for cat in categories:
        cat_df = filtered_pantry[filtered_pantry["category"] == cat]
        cat_icon = get_food_icon("", cat)
        with st.expander(f"{cat_icon} {cat} ({len(cat_df)})", expanded=bool(search)):
            for _, row in cat_df.iterrows():
                icon = get_food_icon(row["name"], cat)
                ing_id = int(row["ingredient_id"])
                g_per_u = float(row["grams_per_unit"])
                c_info, c_minus, c_plus, c_empty = st.columns([3.5, 0.7, 0.7, 0.7])
                with c_info:
                    sub_tag = f" `({row['substitution_group']})`" if pd.notna(row["substitution_group"]) else ""
                    badge = format_stock_badge(row["units_on_hand"], row["unit_label"], row["grams_on_hand"])
                    st.markdown(f"{icon} **{row['name']}**{sub_tag}  \n{badge}")
                with c_minus:
                    if st.button("−1", key=f"minus_{ing_id}", width="stretch", help=f"Remove 1 {row['unit_label']}"):
                        adjust_pantry_by_unit(ing_id, -g_per_u, row["name"], row["unit_label"])
                        st.rerun()
                with c_plus:
                    if st.button("+1", key=f"plus_{ing_id}", width="stretch", help=f"Add 1 {row['unit_label']}"):
                        adjust_pantry_by_unit(ing_id, g_per_u, row["name"], row["unit_label"])
                        st.rerun()
                with c_empty:
                    if st.button("0", key=f"empty_{ing_id}", width="stretch", help="Mark empty (0g)"):
                        empty_pantry_item(ing_id, row["name"])
                        st.rerun()


# ==========================================
# TAB 3: AI RECIPE IMPORTER & MANUAL BUILDER
# ==========================================
with tab_add:
    all_ingredients = load_pantry()[["ingredient_id", "name"]].sort_values("name")
    ing_name_to_id = dict(zip(all_ingredients["name"], all_ingredients["ingredient_id"]))
    ing_lower_to_id = {k.lower(): v for k, v in ing_name_to_id.items()}
    ing_options = all_ingredients["name"].tolist()

    # --- SECTION A: AI RECIPE IMPORTER ---
    st.subheader("✨ AI Recipe Importer")
    st.caption("Paste a recipe or describe a meal—Gemini will match your pantry, convert to grams, and estimate macros for any new ingredients.")

    ai_input = st.text_area(
        "Paste recipe or describe meal",
        placeholder="e.g., 4 servings of spicy baked salmon rice bowls with 2 salmon fillets, 1 cup dry jasmine rice, 2 tbsp soy sauce, 1 tbsp sriracha mayo, and 1 cucumber",
        height=100,
        label_visibility="collapsed",
    )

    if st.button("✨ Parse Recipe with AI", type="primary", width="stretch"):
        if not ai_input.strip():
            st.warning("Paste a recipe or describe a meal first.")
        else:
            with st.spinner("Analyzing ingredients and macros..."):
                try:
                    parsed = parse_recipe_with_ai(ai_input.strip(), ing_options)
                    st.session_state["ai_parsed_recipe"] = parsed
                except Exception as e:
                    st.error(f"AI parsing failed: {e}")

    parsed = st.session_state.get("ai_parsed_recipe")
    if parsed:
        with st.container(border=True):
            st.markdown(f"### {get_food_icon(parsed['name'])} {parsed['name']}")
            st.caption(
                f"{parsed['meal_type']} • {parsed['servings']} servings • "
                f"{parsed['prep_time_mins']} mins • {parsed.get('notes', '')}"
            )

            preview_rows = []
            new_ings = []
            for item in parsed.get("ingredients", []):
                exists = item["name"].lower() in ing_lower_to_id
                status = "✅ In Pantry DB" if exists else "🆕 New Ingredient"
                preview_rows.append(
                    {
                        "Ingredient": item["name"],
                        "Grams (Batch)": round(float(item["grams_required"]), 1),
                        "Status": status,
                    }
                )
                if not exists:
                    new_ings.append(item)

            st.dataframe(pd.DataFrame(preview_rows), width="stretch", hide_index=True)

            stock_new = True
            if new_ings:
                st.caption(f"**{len(new_ings)} new ingredient(s)** will be added with estimated per-100g macros:")
                for ni in new_ings:
                    st.caption(
                        f"• **{ni['name']}** ({ni.get('category', 'Pantry/Sauce')}, 1 {ni.get('unit_label', 'pack')} = {ni.get('grams_per_unit', 250)}g) — "
                        f"{ni.get('calories_per_100g', 0)} kcal | {ni.get('protein_per_100g', 0)}g P | {ni.get('fiber_per_100g', 0)}g F per 100g"
                    )
                stock_new = st.checkbox("Start new ingredients with 2 full packages in pantry", value=True)

            b1, b2 = st.columns(2)
            with b1:
                if st.button("✅ Save AI Recipe", type="primary", width="stretch"):
                    try:
                        conn = get_connection()
                        cur = conn.cursor()

                        added_ing_count = 0
                        for ni in new_ings:
                            name_clean = ni["name"].strip()
                            if name_clean.lower() not in ing_lower_to_id:
                                g_unit = float(ni.get("grams_per_unit", 250.0))
                                cur.execute(
                                    """
                                    INSERT INTO ingredients (
                                        name, category, calories_per_100g, protein_per_100g,
                                        carbs_per_100g, fat_per_100g, fiber_per_100g,
                                        contains_pork, unit_label, grams_per_unit
                                    ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?);
                                    """,
                                    (
                                        name_clean,
                                        ni.get("category", "Pantry/Sauce"),
                                        float(ni.get("calories_per_100g", 0.0)),
                                        float(ni.get("protein_per_100g", 0.0)),
                                        float(ni.get("carbs_per_100g", 0.0)),
                                        float(ni.get("fat_per_100g", 0.0)),
                                        float(ni.get("fiber_per_100g", 0.0)),
                                        ni.get("unit_label", "pack"),
                                        g_unit,
                                    ),
                                )
                                new_ing_id = cur.lastrowid
                                ing_lower_to_id[name_clean.lower()] = new_ing_id
                                start_g = (g_unit * 2) if stock_new else 0.0
                                cur.execute(
                                    "INSERT INTO pantry_inventory (ingredient_id, grams_on_hand, low_stock_threshold_g) VALUES (?, ?, 100.0);",
                                    (new_ing_id, start_g),
                                )
                                added_ing_count += 1

                        cur.execute(
                            """
                            INSERT INTO recipes (name, meal_type, prep_time_mins, servings, notes)
                            VALUES (?, ?, ?, ?, ?);
                            """,
                            (
                                parsed["name"].strip(),
                                parsed["meal_type"],
                                int(parsed.get("prep_time_mins", 20)),
                                float(parsed.get("servings", 1.0)),
                                parsed.get("notes", ""),
                            ),
                        )
                        new_recipe_id = cur.lastrowid

                        combined = {}
                        for item in parsed.get("ingredients", []):
                            iid = int(ing_lower_to_id[item["name"].strip().lower()])
                            grams = float(item["grams_required"])
                            abs_f = float(item.get("absorption_factor", 1.0))
                            if iid in combined:
                                combined[iid][0] += grams
                            else:
                                combined[iid] = [grams, abs_f]

                        for iid, (grams, abs_f) in combined.items():
                            cur.execute(
                                """
                                INSERT INTO recipe_ingredients (recipe_id, ingredient_id, grams_required, absorption_factor)
                                VALUES (?, ?, ?, ?);
                                """,
                                (new_recipe_id, iid, round(grams, 1), abs_f),
                            )

                        conn.commit()
                        conn.close()
                        del st.session_state["ai_parsed_recipe"]
                        ing_note = f" + {added_ing_count} new ingredient(s)" if added_ing_count else ""
                        st.session_state["flash_msg"] = (
                            f"Added '{parsed['name']}'{ing_note} to your rotation!",
                            "✅",
                        )
                        st.rerun()
                    except Exception as e:
                        st.error(f"Could not save AI recipe: {e}")
            with b2:
                if st.button("🗑️ Discard", width="stretch"):
                    del st.session_state["ai_parsed_recipe"]
                    st.rerun()

    st.divider()

    # --- SECTION B: MANUAL RECIPE BUILDER ---
    with st.expander("➕ Missing an ingredient? Quick-add it manually"):
        with st.form("quick_add_ingredient", clear_on_submit=True):
            ing_name = st.text_input("Ingredient Name", placeholder="e.g., Kirkland Frozen Blueberries")
            c1, c2 = st.columns(2)
            with c1:
                ing_cat = st.selectbox("Category", ["Protein", "Produce", "Dairy", "Carb/Grain", "Pantry/Sauce", "Snack"])
                unit_lbl = st.text_input("Package Unit", value="bag", placeholder="e.g., box, bag, pack, jar")
                grams_unit = st.number_input("Grams per Package", min_value=1.0, value=454.0, step=10.0)
                start_units = st.number_input("Starting Stock (Packages)", min_value=0.0, value=1.0, step=1.0)
            with c2:
                cal_100 = st.number_input("Calories / 100g", min_value=0.0, step=1.0)
                pro_100 = st.number_input("Protein (g) / 100g", min_value=0.0, step=0.5)
                carb_100 = st.number_input("Carbs (g) / 100g", min_value=0.0, step=0.5)
                fat_100 = st.number_input("Fat (g) / 100g", min_value=0.0, step=0.5)
                fib_100 = st.number_input("Fiber (g) / 100g", min_value=0.0, step=0.5)

            if st.form_submit_button("Add Ingredient", width="stretch"):
                if not ing_name.strip():
                    st.error("Please enter an ingredient name.")
                else:
                    try:
                        conn = get_connection()
                        cur = conn.cursor()
                        cur.execute(
                            """
                            INSERT INTO ingredients (
                                name, category, calories_per_100g, protein_per_100g,
                                carbs_per_100g, fat_per_100g, fiber_per_100g,
                                contains_pork, unit_label, grams_per_unit
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?);
                            """,
                            (
                                ing_name.strip(), ing_cat, cal_100, pro_100,
                                carb_100, fat_100, fib_100, unit_lbl.strip() or "pack", grams_unit,
                            ),
                        )
                        new_id = cur.lastrowid
                        cur.execute(
                            "INSERT INTO pantry_inventory (ingredient_id, grams_on_hand, low_stock_threshold_g) VALUES (?, ?, 100.0);",
                            (new_id, round(start_units * grams_unit, 1)),
                        )
                        conn.commit()
                        conn.close()
                        st.session_state["flash_msg"] = (
                            f"Added '{ing_name}' ({start_units} {unit_lbl}) to your pantry!",
                            "✅",
                        )
                        st.rerun()
                    except Exception as e:
                        st.error(f"Could not add ingredient: {e}")

    st.subheader("Manual Recipe Builder")
    r_name = st.text_input("Recipe Name", placeholder="e.g., Spicy Tofu & Edamame Rice Bowl")
    rc1, rc2, rc3 = st.columns(3)
    with rc1:
        r_type = st.selectbox("Meal Type", ["Breakfast", "Lunch/Dinner", "Snack"])
    with rc2:
        r_servings = st.number_input("Servings (Batch)", min_value=1.0, value=4.0, step=1.0)
    with rc3:
        r_prep = st.number_input("Prep Time (mins)", min_value=1, value=20, step=5)
    r_notes = st.text_input("Notes (optional)", placeholder="e.g., Stovetop, 4-day meal prep")

    st.markdown("**Ingredients (Full Batch Amounts)**")
    st.caption("Click the **+** row at the bottom of the table to add as many ingredients as you need.")

    starter_rows = pd.DataFrame(
        [
            {"Ingredient": None, "Grams": 0.0, "Absorption": 1.0},
            {"Ingredient": None, "Grams": 0.0, "Absorption": 1.0},
            {"Ingredient": None, "Grams": 0.0, "Absorption": 1.0},
        ]
    )

    edited_ings = st.data_editor(
        starter_rows,
        num_rows="dynamic",
        width="stretch",
        hide_index=True,
        column_config={
            "Ingredient": st.column_config.SelectboxColumn("Ingredient", options=ing_options, required=False),
            "Grams": st.column_config.NumberColumn("Grams (Full Batch)", min_value=0.0, step=5.0, format="%.1f"),
            "Absorption": st.column_config.NumberColumn(
                "Absorption", min_value=0.1, max_value=1.0, step=0.05, default=1.0,
                help="1.0 = eat all of it; 0.25 = leftover broth",
            ),
        },
        key="recipe_ing_editor",
    )

    if st.button("💾 Save Recipe to Rotation", type="primary", width="stretch"):
        valid_rows = edited_ings.dropna(subset=["Ingredient"])
        valid_rows = valid_rows[valid_rows["Grams"] > 0]

        if not r_name.strip():
            st.error("Please enter a recipe name.")
        elif valid_rows.empty:
            st.error("Please add at least one ingredient with grams > 0.")
        else:
            try:
                conn = get_connection()
                cur = conn.cursor()
                cur.execute(
                    """
                    INSERT INTO recipes (name, meal_type, prep_time_mins, servings, notes)
                    VALUES (?, ?, ?, ?, ?);
                    """,
                    (r_name.strip(), r_type, int(r_prep), float(r_servings), r_notes.strip()),
                )
                new_recipe_id = cur.lastrowid

                grouped = valid_rows.groupby("Ingredient", as_index=False).agg(
                    {"Grams": "sum", "Absorption": "first"}
                )
                for _, row in grouped.iterrows():
                    ing_id = int(ing_name_to_id[row["Ingredient"]])
                    abs_val = float(row["Absorption"]) if pd.notna(row["Absorption"]) else 1.0
                    cur.execute(
                        """
                        INSERT INTO recipe_ingredients (recipe_id, ingredient_id, grams_required, absorption_factor)
                        VALUES (?, ?, ?, ?);
                        """,
                        (new_recipe_id, ing_id, float(row["Grams"]), abs_val),
                    )

                conn.commit()
                conn.close()
                st.session_state["flash_msg"] = (
                    f"Saved '{r_name}' to your rotation!",
                    "✅",
                )
                st.rerun()
            except Exception as e:
                st.error(f"Could not save recipe: {e}")


# ==========================================
# TAB 4: RECIPE BOOK (VIEW & DELETE)
# ==========================================
with tab_recipes:
    st.subheader("Your Recipe Rotation")
    all_recipes_df = load_all_recipes()

    f1, f2 = st.columns([2, 1])
    with f1:
        r_search = st.text_input("🔍 Search recipes", placeholder="e.g., salmon, tofu, waffle...")
    with f2:
        r_filter = st.selectbox("Filter", ["All", "Breakfast", "Lunch/Dinner", "Snack"])

    filtered_r = all_recipes_df.copy()
    if r_search:
        filtered_r = filtered_r[filtered_r["recipe_name"].str.contains(r_search, case=False, na=False)]
    if r_filter != "All":
        filtered_r = filtered_r[filtered_r["meal_type"] == r_filter]

    st.caption(f"Showing **{len(filtered_r)}** of **{len(all_recipes_df)}** recipes")

    for _, row in filtered_r.iterrows():
        icon = get_food_icon(row["recipe_name"])
        with st.container(border=True):
            c_info, c_del = st.columns([4, 1])
            with c_info:
                st.markdown(f"**{icon} {row['recipe_name']}**")
                st.caption(
                    f"{row['meal_type']} • {row['calories']:.0f} kcal • "
                    f"{row['protein_g']:.1f}g P • {row['fiber_g']:.1f}g F • "
                    f"{int(row['servings'])} serv"
                )
            with c_del:
                if st.button("🗑️", key=f"del_r_{row['recipe_id']}", width="stretch", help="Delete recipe"):
                    delete_recipe(int(row["recipe_id"]))
                    st.session_state["flash_msg"] = (f"Deleted '{row['recipe_name']}' from your rotation.", "🗑️")
                    st.rerun()


# ==========================================
# TAB 5: CHARTS & MEAL HISTORY
# ==========================================
with tab_charts:
    st.subheader("Recipe Protein-to-Calorie Efficiency")
    recipes_df = load_all_recipes()
    recipes_df["protein_per_100kcal"] = (
        recipes_df["protein_g"] / recipes_df["calories"].replace(0, 1) * 100
    ).round(1)

    top_protein = recipes_df.sort_values("protein_per_100kcal", ascending=False).head(12)
    chart = (
        alt.Chart(top_protein)
        .mark_bar(cornerRadiusEnd=4)
        .encode(
            x=alt.X("protein_per_100kcal:Q", title="Protein (g) per 100 kcal"),
            y=alt.Y("recipe_name:N", sort="-x", title=""),
            color=alt.Color("meal_type:N", title="Meal Type"),
            tooltip=["recipe_name", "calories", "protein_g", "fiber_g", "protein_per_100kcal"],
        )
        .properties(height=360)
    )
    st.altair_chart(chart, width="stretch")

    st.divider()
    st.subheader("Recent Cooked Batches")
    log_df = load_meal_log()
    if log_df.empty:
        st.caption("No meals logged yet. Click **Cook** on any meal in your plan to track it here.")
    else:
        st.dataframe(log_df, width="stretch", hide_index=True)
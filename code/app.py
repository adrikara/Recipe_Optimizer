import streamlit as st
import pandas as pd
import altair as alt
from optimizer import get_connection, optimize_daily_plan, log_cooked_meal

st.set_page_config(
    page_title="Macro & Pantry Optimizer",
    page_icon="🥗",
    layout="centered",
)


# ==========================================
# HELPER: CUTE FOOD ICONS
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
    df = pd.read_sql_query("SELECT * FROM v_recipe_macros_per_serving;", conn)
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


def save_pantry_unit(ingredient_id: int, grams_per_unit: float):
    key = f"pantry_u_{ingredient_id}"
    new_grams = round(float(st.session_state[key]) * grams_per_unit, 1)
    conn = get_connection()
    conn.execute(
        """
        UPDATE pantry_inventory
        SET grams_on_hand = ?, last_updated = CURRENT_TIMESTAMP
        WHERE ingredient_id = ?;
        """,
        (new_grams, ingredient_id),
    )
    conn.commit()
    conn.close()


def restock_one_unit(ingredient_id: int, grams_per_unit: float, name: str, unit_label: str):
    key = f"pantry_u_{ingredient_id}"
    new_units = round(float(st.session_state[key]) + 1.0, 2)
    st.session_state[key] = new_units
    new_grams = round(new_units * grams_per_unit, 1)
    conn = get_connection()
    conn.execute(
        """
        UPDATE pantry_inventory
        SET grams_on_hand = ?, last_updated = CURRENT_TIMESTAMP
        WHERE ingredient_id = ?;
        """,
        (new_grams, ingredient_id),
    )
    conn.commit()
    conn.close()
    st.toast(f"Added 1 {unit_label} of {name}!", icon="🛒")


# ==========================================
# APP HEADER
# ==========================================
st.title("🥗 Macro & Pantry Optimizer")
goals = load_goals()

tab_plan, tab_pantry, tab_charts, tab_add = st.tabs(
    ["📋 Meal Plan", "🧺 Pantry", "📊 Charts", "➕ Add Recipe"]
)


# ==========================================
# TAB 1: MEAL PLAN GENERATOR
# ==========================================
with tab_plan:
    st.subheader("Batch Meal-Prep Planner")

    col1, col2 = st.columns(2)
    with col1:
        batch_days = st.radio("Batch Length (Days)", options=[4, 5], horizontal=True)
    with col2:
        rotate_menu = st.toggle(
            "Rotate Menu",
            value=False,
            help="Skip the Lunch/Dinner mains from your last logged batch.",
        )

    if st.button("✨ Generate Optimal Plan", type="primary", width="stretch"):
        plan = optimize_daily_plan(batch_days=batch_days, rotate_menu=rotate_menu)
        st.session_state["current_plan"] = plan
        st.session_state["current_batch_days"] = batch_days

    plan = st.session_state.get("current_plan")
    active_days = st.session_state.get("current_batch_days", batch_days)

    if plan is None:
        st.info("Tap **Generate Optimal Plan** to build a menu from your current pantry stock.")
    else:
        tot_cal = plan["calories"].sum()
        tot_pro = plan["protein_g"].sum()
        tot_fib = plan["fiber_g"].sum()
        tot_carb = plan["carbs_g"].sum()
        tot_fat = plan["fat_g"].sum()

        m1, m2, m3 = st.columns(3)
        m1.metric("Calories", f"{tot_cal:.0f} kcal", f"Target: {goals['target_calories']:.0f}")
        m2.metric("Protein", f"{tot_pro:.1f} g", f"Min: {goals['min_protein_g']:.0f} g")
        m3.metric("Fiber", f"{tot_fib:.1f} g", f"Min: {goals['min_fiber_g']:.0f} g")

        st.caption(f"Carbs: **{tot_carb:.1f}g**  |  Fat: **{tot_fat:.1f}g**  |  Stock verified for **{active_days} days**")
        st.divider()

        for _, row in plan.iterrows():
            icon = get_food_icon(row["recipe_name"])
            with st.container(border=True):
                c_info, c_btn = st.columns([3, 1.3])
                with c_info:
                    st.markdown(f"**{icon} {row['recipe_name']}**")
                    st.caption(
                        f"{row['meal_type']} • {row['calories']:.0f} kcal • "
                        f"{row['protein_g']:.1f}g P • {row['fiber_g']:.1f}g F"
                    )
                with c_btn:
                    if st.button(
                        f"Cook {active_days}d",
                        key=f"cook_{row['recipe_id']}",
                        width="stretch",
                    ):
                        log_cooked_meal(int(row["recipe_id"]), servings_cooked=active_days)
                        for k in list(st.session_state.keys()):
                            if k.startswith("pantry_u_"):
                                del st.session_state[k]
                        st.toast(f"Logged {active_days} servings of {row['recipe_name']} & updated pantry!", icon="✅")


# ==========================================
# TAB 2: PANTRY INVENTORY (INTUITIVE UNITS)
# ==========================================
with tab_pantry:
    st.subheader("Live Pantry Stock")
    st.caption("Edits and +1 restocks save automatically.")
    pantry_df = load_pantry()

    low_stock = pantry_df[pantry_df["grams_on_hand"] <= pantry_df["low_stock_threshold_g"]]
    if not low_stock.empty:
        with st.expander(f"⚠️ Low Stock Alerts ({len(low_stock)} items)", expanded=True):
            for _, item in low_stock.iterrows():
                icon = get_food_icon(item["name"], item["category"])
                st.write(
                    f"{icon} **{item['name']}** — "
                    f"{item['units_on_hand']:.2f} {item['unit_label']} ({item['grams_on_hand']:.0f}g)"
                )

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
                c1, c2, c3 = st.columns([2.2, 1.2, 0.7])
                with c1:
                    sub_tag = f" `({row['substitution_group']})`" if pd.notna(row["substitution_group"]) else ""
                    st.markdown(f"{icon} **{row['name']}**{sub_tag}")
                    st.caption(f"{row['unit_label']} • {row['grams_on_hand']:.0f}g total")
                with c2:
                    st.number_input(
                        row["unit_label"],
                        min_value=0.0,
                        value=float(row["units_on_hand"]),
                        step=0.5,
                        key=f"pantry_u_{ing_id}",
                        label_visibility="collapsed",
                        on_change=save_pantry_unit,
                        args=(ing_id, g_per_u),
                    )
                with c3:
                    st.button(
                        "+1",
                        key=f"restock_{ing_id}",
                        width="stretch",
                        on_click=restock_one_unit,
                        args=(ing_id, g_per_u, row["name"], row["unit_label"]),
                    )


# ==========================================
# TAB 3: CHARTS & MEAL HISTORY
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


# ==========================================
# TAB 4: ADD FULL RECIPE (+ QUICK-ADD INGREDIENT)
# ==========================================
with tab_add:
    with st.expander("➕ Missing an ingredient? Quick-add it to your database"):
        with st.form("quick_add_ingredient", clear_on_submit=True):
            ing_name = st.text_input("Ingredient Name", placeholder="e.g., Kirkland Frozen Blueberries")
            c1, c2 = st.columns(2)
            with c1:
                ing_cat = st.selectbox("Category", ["Protein", "Produce", "Dairy", "Carb/Grain", "Pantry/Sauce", "Snack"])
                unit_lbl = st.text_input("Package Unit", value="bag", placeholder="e.g., box, bag, pack, jar")
                grams_unit = st.number_input("Grams per Package", min_value=1.0, value=454.0, step=10.0)
                start_units = st.number_input("Starting Stock (Packages)", min_value=0.0, value=1.0, step=0.5)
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
                        st.success(f"Added **{ing_name}** ({start_units} {unit_lbl})! You can now pick it below.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Could not add ingredient: {e}")

    st.subheader("Add a New Recipe")
    all_ingredients = load_pantry()[["ingredient_id", "name"]].sort_values("name")
    ing_name_to_id = dict(zip(all_ingredients["name"], all_ingredients["ingredient_id"]))
    ing_options = all_ingredients["name"].tolist()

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
                st.success(f"Saved **{r_name}** to your rotation! It is now live in the optimizer and charts.")
            except Exception as e:
                st.error(f"Could not save recipe: {e}")
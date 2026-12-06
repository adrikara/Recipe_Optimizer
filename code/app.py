import streamlit as st
import pandas as pd
import altair as alt
from optimizer import get_connection, optimize_daily_plan, log_cooked_meal

# Mobile-friendly centered layout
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
        "shrimp": "🍤",
        "salmon": "🐟",
        "beef": "🥩",
        "tofu": "🧊",
        "egg": "🥚",
        "pepperoni": "🍕",
        "cheese": "🧀",
        "yogurt": "🥣",
        "milk": "🥛",
        "butter": "🧈",
        "broccoli": "🥦",
        "spinach": "🥬",
        "kale": "🥬",
        "lettuce": "🥬",
        "tomato": "🍅",
        "carrot": "🥕",
        "cucumber": "🥒",
        "pickle": "🥒",
        "garlic": "🧄",
        "onion": "🧅",
        "ginger": "🫚",
        "lime": "🍋‍🟩",
        "mango": "🥭",
        "pineapple": "🍍",
        "apple": "🍎",
        "pomegranate": "🫐",
        "corn": "🌽",
        "pepper": "🌶️",
        "chili": "🌶️",
        "buldak": "🌶️",
        "rice": "🍚",
        "pasta": "🍝",
        "noodle": "🍜",
        "ramen": "🍜",
        "potato": "🥔",
        "flour": "🌾",
        "lentil": "🫘",
        "edamame": "🫛",
        "chickpea": "🫘",
        "popcorn": "🍿",
        "ice cream": "🍨",
        "honey": "🍯",
        "tea": "🍵",
        "pancake": "🥞",
        "waffle": "🧇",
        "biscuit": "🥐",
        "salad": "🥗",
    }
    for key, icon in keyword_icons.items():
        if key in n:
            return icon

    category_icons = {
        "Protein": "🍗",
        "Produce": "🥦",
        "Dairy": "🥛",
        "Carb/Grain": "🍚",
        "Pantry/Sauce": "🫙",
        "Snack": "🥨",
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
            p.grams_on_hand,
            p.low_stock_threshold_g
        FROM ingredients i
        JOIN pantry_inventory p ON i.ingredient_id = p.ingredient_id
        ORDER BY i.category, i.name;
        """,
        conn,
    )
    conn.close()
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


# ==========================================
# APP HEADER
# ==========================================
st.title("🥗 Macro & Pantry Optimizer")
goals = load_goals()

tab_plan, tab_pantry, tab_charts, tab_add = st.tabs(
    ["📋 Meal Plan", "🧺 Pantry", "📊 Charts", "➕ Add New"]
)


# ==========================================
# TAB 1: MEAL PLAN GENERATOR
# ==========================================
with tab_plan:
    st.subheader("Batch Meal-Prep Planner")

    col1, col2 = st.columns(2)
    with col1:
        batch_days = st.radio(
            "Batch Length (Days)",
            options=[4, 5],
            horizontal=True,
        )
    with col2:
        rotate_menu = st.toggle(
            "Rotate Menu",
            value=False,
            help="Skip the Lunch/Dinner mains from your last logged batch.",
        )

    if st.button("✨ Generate Optimal Plan", type="primary", use_container_width=True):
        plan = optimize_daily_plan(batch_days=batch_days, rotate_menu=rotate_menu)
        st.session_state["current_plan"] = plan
        st.session_state["current_batch_days"] = batch_days

    plan = st.session_state.get("current_plan")
    active_days = st.session_state.get("current_batch_days", batch_days)

    if plan is None:
        st.info("Tap **Generate Optimal Plan** to build a menu from your current pantry stock.")
    else:
        # Daily Macro Summary Metrics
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

        # Display Each Meal Card with "Mark as Cooked" Button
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
                        use_container_width=True,
                    ):
                        log_cooked_meal(int(row["recipe_id"]), servings_cooked=active_days)
                        st.toast(f"Logged {active_days} servings of {row['recipe_name']} & updated pantry!", icon="✅")


# ==========================================
# TAB 2: PANTRY INVENTORY (WITH ICONS)
# ==========================================
with tab_pantry:
    st.subheader("Live Pantry Stock")
    pantry_df = load_pantry()

    # Low-stock alert banner
    low_stock = pantry_df[pantry_df["grams_on_hand"] <= pantry_df["low_stock_threshold_g"]]
    if not low_stock.empty:
        with st.expander(f"⚠️ Low Stock Alerts ({len(low_stock)} items)", expanded=True):
            for _, item in low_stock.iterrows():
                icon = get_food_icon(item["name"], item["category"])
                st.write(f"{icon} **{item['name']}** — {item['grams_on_hand']:.0f}g left")

    search = st.text_input("🔍 Search ingredients", placeholder="e.g., tofu, salmon, pasta...")
    filtered_pantry = (
        pantry_df[pantry_df["name"].str.contains(search, case=False, na=False)]
        if search
        else pantry_df
    )

    categories = filtered_pantry["category"].dropna().unique().tolist()
    updates = {}

    for cat in categories:
        cat_df = filtered_pantry[filtered_pantry["category"] == cat]
        cat_icon = get_food_icon("", cat)
        with st.expander(f"{cat_icon} {cat} ({len(cat_df)})", expanded=bool(search)):
            for _, row in cat_df.iterrows():
                icon = get_food_icon(row["name"], cat)
                c1, c2 = st.columns([2.2, 1.3])
                with c1:
                    sub_tag = f" `({row['substitution_group']})`" if pd.notna(row["substitution_group"]) else ""
                    st.markdown(f"{icon} {row['name']}{sub_tag}")
                with c2:
                    new_val = st.number_input(
                        "grams",
                        min_value=0.0,
                        value=float(row["grams_on_hand"]),
                        step=50.0,
                        key=f"pantry_{row['ingredient_id']}",
                        label_visibility="collapsed",
                    )
                    if new_val != float(row["grams_on_hand"]):
                        updates[int(row["ingredient_id"])] = new_val

    if st.button("💾 Save Pantry Changes", type="primary", use_container_width=True):
        if updates:
            conn = get_connection()
            cur = conn.cursor()
            for ing_id, grams in updates.items():
                cur.execute(
                    """
                    UPDATE pantry_inventory
                    SET grams_on_hand = ?, last_updated = CURRENT_TIMESTAMP
                    WHERE ingredient_id = ?;
                    """,
                    (grams, ing_id),
                )
            conn.commit()
            conn.close()
            st.success(f"Updated {len(updates)} ingredient(s)!")
            st.rerun()
        else:
            st.info("No changes to save.")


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
    st.altair_chart(chart, use_container_width=True)

    st.divider()
    st.subheader("Recent Cooked Batches")
    log_df = load_meal_log()
    if log_df.empty:
        st.caption("No meals logged yet. Click **Cook** on any meal in your plan to track it here.")
    else:
        st.dataframe(log_df, use_container_width=True, hide_index=True)


# ==========================================
# TAB 4: ADD NEW INGREDIENT
# ==========================================
with tab_add:
    st.subheader("Add a New Ingredient")
    with st.form("add_ingredient_form", clear_on_submit=True):
        ing_name = st.text_input("Ingredient Name", placeholder="e.g., Kirkland Frozen Blueberries")
        ing_cat = st.selectbox("Category", ["Protein", "Produce", "Dairy", "Carb/Grain", "Pantry/Sauce", "Snack"])
        c1, c2 = st.columns(2)
        with c1:
            cal_100 = st.number_input("Calories / 100g", min_value=0.0, step=1.0)
            pro_100 = st.number_input("Protein (g) / 100g", min_value=0.0, step=0.5)
            carb_100 = st.number_input("Carbs (g) / 100g", min_value=0.0, step=0.5)
        with c2:
            fat_100 = st.number_input("Fat (g) / 100g", min_value=0.0, step=0.5)
            fib_100 = st.number_input("Fiber (g) / 100g", min_value=0.0, step=0.5)
            start_grams = st.number_input("Starting Pantry Stock (g)", min_value=0.0, value=500.0, step=50.0)

        submitted = st.form_submit_button("➕ Add to Database", type="primary", use_container_width=True)
        if submitted:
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
                            carbs_per_100g, fat_per_100g, fiber_per_100g, contains_pork
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, 0);
                        """,
                        (ing_name.strip(), ing_cat, cal_100, pro_100, carb_100, fat_100, fib_100),
                    )
                    new_id = cur.lastrowid
                    cur.execute(
                        "INSERT INTO pantry_inventory (ingredient_id, grams_on_hand, low_stock_threshold_g) VALUES (?, ?, 100.0);",
                        (new_id, start_grams),
                    )
                    conn.commit()
                    conn.close()
                    st.success(f"Added **{ing_name}** ({start_grams:.0f}g) to your pantry!")
                except Exception as e:
                    st.error(f"Could not add ingredient: {e}")
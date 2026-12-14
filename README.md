# 🥗 Macro & Pantry Optimizer (`Recipe_Optimizer`)

[![Live App](https://img.shields.io/badge/Live%20App-Streamlit%20Cloud-FF4B4B?logo=streamlit&logoColor=white)](https://recipeoptimizer-arbdtzt7xfe4zt5ja3vcvg.streamlit.app)

## 🎥 YouTube Presentation
> **Watch the 5-minute walkthrough:** https://youtu.be/KhSFLI4Ke8s?si=i9rjM-FkadlWf0As

---

## 📌 What This Project Is All About
**Macro & Pantry Optimizer** is a full-stack meal-prep decision support system built to eliminate the guessing in weekly cooking. Instead of tracking macros in one app and manually checking what's in the fridge in another, this web app links a live **SQLite pantry inventory** directly to a **Mixed-Integer Linear Programming (MILP)** optimization engine.

With one click, it generates an optimal **4- or 5-day batch meal plan** (organized into **Breakfast**, **Lunch/Dinner**, and **Snacks**) that:
- Hits daily **calorie, protein, and fiber targets**
- Only recommends recipes you have enough **pantry stock** to cook
- Automatically **depletes exact ingredient grams** from your pantry when you click **Cook**
- Lets you import new recipes in plain English using **Gemini AI**
- Runs on mobile as a **Progressive Web App (PWA)** via Chrome *Add to Home screen*

---

## 🏗️ System Architecture (Mermaid)

```mermaid
flowchart TD
    A[User / Mobile Browser PWA] --> B[Streamlit Frontend<br/>code/app.py]
    B --> C[(SQLite Database<br/>recipe_optimizer.db)]
    B --> D[PuLP MILP Optimizer<br/>code/optimizer.py]
    B --> E[Gemini 3.5 Flash-Lite API<br/>AI Recipe Importer]

    C <-->|Read Pantry & Recipes /<br/>Deduct Cooked Grams| D
    E -->|Structured JSON:<br/>Grams + USDA Macros| C
    D -->|Optimal 4- or 5-Day<br/>Meal Plan| B
```

---

## 🛠️ Tech Stack & Tools
- **Frontend & Deployment:** Streamlit (`layout="wide"`, mobile-responsive PWA), deployed on **Streamlit Community Cloud**
- **Optimization Engine:** Python + **PuLP** (`pulp[cbc]` / `COIN_CMD` MILP solver)
- **Database:** **SQLite3** (relational schema with `ingredients`, `pantry_inventory`, `recipes`, `recipe_ingredients`, `daily_goals`, `meal_log`, and the macro-calculating SQL view `v_recipe_macros_per_serving`)
- **Data & Visualization:** Pandas, Altair
- **AI Integration:** Google GenAI Python SDK (`google-genai`, `gemini-3.5-flash-lite` with structured JSON output)
- **Version Control & IDE:** Git, GitHub, VS Code

---

## 🤖 How I Used AI Tools

### What Tools I Used
- **Gemini (Chat & API):** Used both as a development/debugging partner and embedded directly inside the app via the `google-genai` SDK for the **AI Recipe Importer**.

### How I Used Them
- **Database & Schema Design:** Helped structure the normalized SQLite tables, macro-per-serving SQL views, and seed data with grocery package units (bags, boxes, packs, cartons).
- **Optimization Modeling:** Translated meal-prep rules (batch length, menu rotation, pantry stock limits, and macro targets) into PuLP MILP constraints.
- **In-App AI Recipe Importer:** Engineered a structured JSON prompt in `code/app.py` that takes free-text recipes, matches existing pantry ingredient names, converts household measurements (cups, tbsp, fillets) into grams, and estimates per-100g macros for new ingredients.
- **Deployment Debugging:** Helped troubleshoot cloud deployment errors on Streamlit Community Cloud (database initialization race conditions and solver configuration).

### Shortcomings, Challenges & What AI Couldn't Do
- **Why I Avoided Autonomous Terminal Agents (Codex vs. Gemini):** While
  terminal-based coding agents like Codex can generate and edit files
  automatically, I intentionally chose not to use them for this project.
  I don't enjoy working heavily in the terminal, and on a free account,
  I risked burning through my token limit mid-project and getting stuck
  with broken code. Even though switching back and forth between Gemini
  and VS Code was a bit tedious, walking through changes step-by-step
  gave me much better control and a real understanding of how the app
  works—instead of letting my computer do everything as a black box.
- **Cloud Solver Version Mismatches:** AI initially suggested
  `pulp.PULP_CBC_CMD`, which worked on older PuLP versions but threw an
  `AttributeError` on Streamlit Cloud's PuLP 4.x environment. I had to
  read the cloud tracebacks and switch to `pulp[cbc]` in
  `requirements.txt` with `COIN_CMD`.
- **UX & Inventory Logic Bugs:** Early AI-generated pantry controls used
  decimal number inputs and a flat 100g low-stock threshold, which
  falsely flagged small snack packs (e.g., 3 packs of Dry-Roasted
  Edamame = 90g). Hands-on testing caught these issues, and I redesigned
  the pantry around whole-package `+1 / −1 / 0` buttons and
  `< 1.0 package` low-stock alerts.
- **Ingredient Naming Consistency:** Without explicitly passing the live
  list of existing database ingredients into the Gemini prompt, the AI
  would create duplicate ingredients (e.g., `"tofu"` instead of
  `"Extra-Firm Tofu"`).
- **Ephemeral Cloud Storage:** SQLite works seamlessly locally, but
  Streamlit Community Cloud wipes local `.db` files on server
  reboot—requiring a `@st.cache_resource` auto-initializer to safely
  rebuild from `schema.sql` and `seed.sql` on startup.

---

## 📊 Data Sources
- **Nutrition & Macro Data:** USDA FoodData Central and nutrition labels from my actual grocery staples (per-100g calories, protein, carbs, fat, and fiber, plus package weights in grams).
- **Recipe & Pantry Data:** Personal meal-prep rotation and pantry inventory stored in `code/schema.sql` and `code/seed.sql`.
- **On-Demand Macro Estimates:** Gemini `gemini-3.5-flash-lite` for estimating per-100g USDA macros and package sizes when importing new recipes.

---

## 📈 Analysis

### Descriptive Analytics
- **Live Pantry & Low-Stock Tracking:** Aggregates current inventory in both exact grams and intuitive grocery package units, automatically flagging any ingredient with `< 1.0` package remaining and offering one-click restocking.
- **Protein-to-Calorie Efficiency Chart:** An interactive **Altair** horizontal bar chart in the **📊 Charts** tab ranks recipes by **grams of protein per 100 kcal**, color-coded by meal type, to highlight the most macro-efficient meals in the rotation.
- **Meal History Log:** Tracks recently cooked batches (`meal_log`) with dates, recipe names, meal types, and servings cooked.

### Prescriptive Analytics
- **MILP Batch Meal-Prep Optimizer (`code/optimizer.py`):** Formulates daily meal selection as a Mixed-Integer Linear Program using PuLP:
  - **Decision Variables:** Binary selection variables for each recipe in the database.
  - **Objective Function:** Optimizes nutritional efficiency and closeness to daily calorie and protein targets.
  - **Constraints:**
    1. Daily calorie, minimum protein, and minimum fiber targets from `daily_goals`.
    2. Balanced meal structure across **Breakfast**, **Lunch/Dinner**, and **Snacks**.
    3. **Pantry Feasibility:** Total grams required across a 4- or 5-day batch cannot exceed `grams_on_hand` in `pantry_inventory`.
    4. **Menu Rotation (Optional Toggle):** Excludes Lunch/Dinner mains from the most recently logged batch to prevent meal fatigue.
  - **Closed-Loop Feedback:** Clicking **🔥 Cook 4d/5d Batch** logs the meal and deducts the exact ingredient grams from the pantry, dynamically updating what is feasible for the next plan.

---

## 📸 Screenshots of the Tool in Action

| 3-Column Optimal Meal Plan | Live Pantry & Low-Stock Alerts |
| :---: | :---: |
| ![Meal Plan](docs/images/meal_plan.png) | ![Pantry](docs/images/pantry.png) |

| AI Recipe Importer | Protein Efficiency Chart |
| :---: | :---: |
| ![AI Importer](docs/images/ai_importer.png) | ![Charts](docs/images/charts.png) |

---

## 🚀 Setup Instructions

### Option 1: Try the Live App (No Setup Required)
Open the deployed web app directly in your browser:
👉 **[https://recipeoptimizer-arbdtzt7xfe4zt5ja3vcvg.streamlit.app](https://recipeoptimizer-arbdtzt7xfe4zt5ja3vcvg.streamlit.app)**

### Option 2: Run Locally

**1. Clone the repository**
```bash
git clone [https://github.com/](https://github.com/)<adrikara>/Recipe_Optimizer.git
cd Recipe_Optimizer
```

**2. Create and activate a virtual environment**
```bash
python -m venv venv
# Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# Mac/Linux:
source venv/bin/activate
```

**3. Install dependencies**
```bash
pip install -r requirements.txt
```

**4. Add your Gemini API key (only needed for the AI Recipe Importer)**
Create a file at `.streamlit/secrets.toml` and paste your free key from [Google AI Studio](https://aistudio.google.com/):
```toml
GEMINI_API_KEY = "your-api-key-here"
```

**5. Run the Streamlit app**
```bash
streamlit run code/app.py
```
The SQLite database (`code/recipe_optimizer.db`) will automatically initialize and seed itself on first launch!
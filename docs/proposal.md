# IE 310 Project Proposal: Recipe Optimizer

## Project Objective

To build a personalized meal-prep tool that calculates the exact nutritional
breakdown of custom home-cooked recipes and tracks live pantry stock. The tool
will determine the optimal daily combination of breakfast, lunch/dinner, and
snacks to hit specific daily targets (1,650 calories, 110g+ protein, and 25g+
fiber) using available ingredients. Finally, it will visualize these daily meal
plans and pantry levels to ensure nutritional goals are met.

## Data to Analyze

A custom SQLite database storing per-100g nutritional values (calories,
protein, carbs, fat, and fiber) for 71 frequently used grocery ingredients, 28
personal recipes/snacks, and live on-hand pantry inventory.

## Descriptive Analysis & Class Tools

- **SQLite & Python (Pandas):** Build the normalized relational database,
  calculate exact per-serving macronutrient breakdowns, and automate pantry
  depletion when meals are cooked.
- **Streamlit & Visualizations:** Create a mobile-friendly web app interface to
  display daily meal plans, edit pantry stock, and visualize macro yields and
  low-stock alerts.
- **Git & GitHub:** Maintain version control and project documentation within
  the `Recipe_Optimizer` repository.

## Prescriptive Optimization Element

An Integer Linear Programming (ILP) model built in Python using PuLP (CBC
solver) to find realistic daily meal combinations from available pantry stock.

- **Objective Function:** Minimize the absolute deviation between the meal
  plan's total calories and the exact 1,650-calorie daily target.
- **Constraints:**
  - Total daily protein >= 110g and total daily fiber >= 25g.
  - Realistic meal structure (1 breakfast, 2 lunch/dinner mains, 1–3 snacks).
  - Live pantry availability (only select recipes with sufficient stock on
    hand, accounting for swappable ingredient groups).
  - Enforce dietary restrictions (pork strictly set to 0; beef capped at max
    2x/week).
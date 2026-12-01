# Progress Report

The **Macronutrient & Pantry Recipe Optimizer** is on track. The database and meal-planning optimizer are both built, tested, and pushed to GitHub.

Right now, the system stores 71 ingredients and 28 recipes/snacks. Using Python, it checks what is currently in stock and builds a daily meal plan that hits my exact nutrition goals. On its first test run, it generated a full day of meals at **1,649.6 calories** (target: 1,650), **113.9g of protein** (min: 110g), and **25.8g of fiber** (min: 25g).

**Roadblocks & Scope Changes:**
- **Minor Tech Hiccups (Resolved):** Ran into a few setup issues with a new version of PuLP (the math solver) and Windows file formatting for GitHub. Both are fixed.
- **Helpful Additions:** Added support for swappable ingredients (like using either basmati or jasmine rice, or regular vs. protein pasta) and a way to track leftover broth so it deducts from the pantry without overcounting calories.

## Tasks

- [x] Define daily nutrition goals (1,650 calories, 110g protein, 25g fiber) and diet rules. Due Nov. 17.
- [x] Collect and convert 28 recipes/snacks and 71 ingredients into gram measurements. Due Nov. 24.
- [x] Build the SQLite database to store recipes, pantry stock, and auto-calculated macros. Due Nov. 30.
- [x] Build and test the Python optimizer that picks daily meals based on available pantry stock. Due Nov. 30.
- [x] Add a function that automatically subtracts ingredients from the pantry when a meal is cooked. Due Nov. 30.
- [x] Push all working backend code to GitHub. Due Nov. 30.
- [ ] Add meal history tracking so the app limits beef to twice a week and avoids repeating meals. Due Dec. 3.
- [ ] Build a simple, mobile-friendly web app so users can view meal plans and update their pantry easily. Due Dec. 6.
- [ ] Add charts for daily macros and low-stock alerts, then finish the README and final report. Due Dec. 10.

## Red Flags

- **Repeating the Same Meals:** Because the math solver always looks for the single best calorie match, it will suggest the exact same menu every day until ingredients run out.
  - *Fix:* Add a meal log so the solver skips recipes cooked in the last few days and automatically enforces the 2x/week beef limit.
- **Updating Pantry Stock:** Typing in gram amounts for 71 ingredients one by one could be tedious.
  - *Fix:* Group ingredients by category (Produce, Dairy, Snacks, etc.) with simple quick-edit inputs and realistic starting amounts.

## Next Steps

Next, I will connect the working Python backend to a mobile-friendly web interface. This will let users see their daily meal plan, click a "Mark as Cooked" button to update their pantry automatically, and edit what they have in stock. After that, I will add weekly variety tracking, simple macro/pantry charts, and wrap up the final documentation.

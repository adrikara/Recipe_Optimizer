import sqlite3
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
conn = sqlite3.connect(BASE_DIR / "recipe_optimizer.db")

conn.executescript((BASE_DIR / "schema.sql").read_text(encoding="utf-8"))
conn.executescript((BASE_DIR / "seed.sql").read_text(encoding="utf-8"))

df_recipes = pd.read_sql_query("SELECT * FROM v_recipe_macros_per_serving;", conn)
print(df_recipes.to_string(index=False))
conn.close()
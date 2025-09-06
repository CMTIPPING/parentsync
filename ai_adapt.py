
#!/usr/bin/env python3
import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"

recipes = pd.read_csv(DATA / "recipes.csv")
ri = pd.read_csv(DATA / "recipe_ingredients.csv")
tags = pd.read_csv(DATA / "ingredient_tags.csv")
subs = pd.read_csv(DATA / "subs.csv")
allergies = pd.read_csv(DATA / "allergies.csv")

# active allergens set
# Extend active allergens with any guest_allergens for today
avail_file = DATA / "availability.csv"
if avail_file.exists():
    avail_df = pd.read_csv(avail_file)
    from datetime import date
    today = date.today().isoformat()
    row = avail_df[avail_df["date"] == today]
    if not row.empty:
        guest_str = str(row.iloc[0].get("guest_allergens","")).strip()
        if guest_str:
            for g in guest_str.split(','):
                g = g.strip()
                if g:
                    active.add(g)

active = set(a["allergen"] for _, a in allergies.iterrows() if bool(a["active"]))

# Build ingredient->allergens map
ing_to_all = {}
for _, row in tags.iterrows():
    ing = row["ingredient"]
    al = str(row["allergen"]).strip()
    if ing not in ing_to_all: ing_to_all[ing] = set()
    if al: ing_to_all[ing].add(al)

# Find conflicts per recipe
conflict_rows = []
adapted_rows = []

for rid in ri["recipe_id"].unique():
    subframe = ri[ri["recipe_id"] == rid].copy()
    recipe_conflicts = []
    for idx, r in subframe.iterrows():
        ing = r["ingredient"]
        ing_all = ing_to_all.get(ing, set())
        blockers = active.intersection(ing_all)
        if blockers:
            # try substitution
            best_sub = None
            for b in blockers:
                cand = subs[(subs["ingredient"] == ing) & (subs["avoid_allergen"] == b)]
                if not cand.empty:
                    best_sub = cand.iloc[0].to_dict()
                    break
            if best_sub:
                # apply substitution
                new_row = r.copy()
                new_row["ingredient"] = best_sub["substitute"]
                new_row["note"] = f"Subbed for {ing} due to {','.join(blockers)}: {best_sub['notes']}"
                adapted_rows.append(new_row)
                recipe_conflicts.append({"recipe_id": rid, "ingredient": ing, "issue": ",".join(blockers), "resolution": f"SUB -> {best_sub['substitute']}"})
            else:
                # keep original but flag as conflict
                adapted_rows.append(r)
                recipe_conflicts.append({"recipe_id": rid, "ingredient": ing, "issue": ",".join(blockers), "resolution": "REMOVE or choose different recipe"})
        else:
            adapted_rows.append(r)

    for c in recipe_conflicts:
        conflict_rows.append(c)

# Save outputs
conflicts_df = pd.DataFrame(conflict_rows)
conflicts_df.to_csv(DATA / "recipe_conflicts.csv", index=False)

adapted_df = pd.DataFrame(adapted_rows)
adapted_df.to_csv(DATA / "adapted_recipe_ingredients.csv", index=False)

# Safe recipes = no conflicts or all conflicts subbed
unsafe = set(conflicts_df[conflicts_df["resolution"].str.contains("REMOVE", na=False)]["recipe_id"]) if not conflicts_df.empty else set()
safe_recipes = recipes[~recipes["recipe_id"].isin(unsafe)]
safe_recipes.to_csv(DATA / "safe_recipes.csv", index=False)

print("Adaptation complete. Conflicts:", len(conflicts_df), "Unsafe recipes:", len(unsafe))

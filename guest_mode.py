#!/usr/bin/env python3
import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"

recipes = pd.read_csv(DATA / "recipes.csv")
ri = pd.read_csv(DATA / "recipe_ingredients.csv")
tags = pd.read_csv(DATA / "ingredient_tags.csv")
subs = pd.read_csv(DATA / "subs.csv")
availability = pd.read_csv(DATA / "availability.csv")
allergies = pd.read_csv(DATA / "allergies.csv")

# Build ingredient->allergens map
ing_to_all = {}
for _, row in tags.iterrows():
    ing = row["ingredient"]
    al = str(row["allergen"]).strip()
    if ing not in ing_to_all:
        ing_to_all[ing] = set()
    if al:
        ing_to_all[ing].add(al)

# subs map by (ingredient, avoid_allergen)
subs_map = {}
for _, r in subs.iterrows():
    subs_map[(r["ingredient"], r["avoid_allergen"])] = (r["substitute"], r["notes"])

def evaluate_recipe_for_allergens(recipe_id, active_allergens):
    """Return status, notes for given recipe against active allergens.
       status: 'safe', 'subbed', 'unsafe'
    """
    r_ing = ri[ri["recipe_id"] == recipe_id]
    status = "safe"
    notes = []
    for _, row in r_ing.iterrows():
        ing = row["ingredient"]
        flags = ing_to_all.get(ing, set()) & active_allergens
        if flags:
            # try substitution for any flagged allergen
            substituted = False
            for al in flags:
                key = (ing, al)
                if key in subs_map:
                    sub_name, sub_note = subs_map[key]
                    substituted = True
                    notes.append(f"{ing}→{sub_name} ({al})")
                    break
            if not substituted:
                status = "unsafe"
                notes.append(f"{ing} blocked ({','.join(flags)})")
                break
            else:
                status = "subbed" if status == "safe" else status
    return status, "; ".join(notes)

# Build guest-safe list for all dates with guest_mode
rows = []
for _, day in availability.iterrows():
    if bool(day.get("guest_mode", False)):
        guest_all = set([a.strip() for a in str(day.get("guest_allergens","")).split(",") if a.strip()])
        # combine with family active allergies
        base_active = set(a["allergen"] for _, a in allergies.iterrows() if bool(a["active"]))
        active = base_active.union(guest_all)
        for rid in recipes["recipe_id"].unique():
            status, notes = evaluate_recipe_for_allergens(rid, active)
            rows.append({
                "date": day["date"],
                "guest_name": day.get("guest_name",""),
                "active_allergens": ",".join(sorted(active)),
                "recipe_id": rid,
                "status": status,
                "notes": notes
            })

guest_df = pd.DataFrame(rows)
guest_df.to_csv(DATA / "guest_safe_recipes.csv", index=False)
print("Guest safe recipes generated:", len(guest_df))

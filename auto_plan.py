#!/usr/bin/env python3
import pandas as pd
from pathlib import Path
from datetime import date, timedelta
import random
random.seed(42)

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"

def read(name):
    p = DATA / name
    return pd.read_csv(p) if p.exists() else pd.DataFrame()

recipes = read("recipes.csv")
ri = read("recipe_ingredients.csv")
availability = read("availability.csv")
guest_safe = read("guest_safe_recipes.csv")
extras = read("extras.csv")

complexity_map = {
    "pulled_pork_sliders": "smoker",
    "grilled_salmon": "quick",
    "smoked_turkey_meatballs": "quick",
    "chicken_skewers": "quick",
    "veggie_quesadillas": "quick",
    "smoked_drumsticks": "smoker",
    "shrimp_tacos": "quick",
    "smoked_chili": "smoker",
    "sausage_sheetpan": "quick",
    "pizza_night": "quick",
    "smoked_ribs": "smoker",
    "bulgogi_beef": "quick",
    "chicken_piccata": "complex",
    "ramen_basic": "complex",
    "golden_curry_katsu": "complex",
    "golden_curry_shortcut": "quick",
}

all_recipes = recipes["recipe_id"].tolist()

extras_on_hand = set()
if not extras.empty:
    for _, row in extras.iterrows():
        try:
            qty = float(row.get("qty", 0) or 0)
        except:
            qty = 0
        if qty > 0:
            ing = str(row.get("ingredient",""))
            if ing:
                extras_on_hand.add(ing)

def fits_complexity(rid, pref):
    r_cx = complexity_map.get(rid, "quick")
    if pref == "smoker":
        return r_cx == "smoker"
    if pref == "complex":
        return r_cx in ("complex","smoker")
    return r_cx == "quick"

def boost_extras(candidates):
    boosted = []
    for rid in candidates:
        score = 0
        if rid == "golden_curry_shortcut" and ("curry_block" in extras_on_hand or "frozen_chicken_katsu" in extras_on_hand):
            score += 2
        if rid == "ramen_basic" and ("ramen_noodles" in extras_on_hand or "miso_paste" in extras_on_hand):
            score += 1
        boosted.append((score, rid))
    boosted.sort(reverse=True)
    return [rid for score, rid in boosted]

start = date.today()
dates = [(start + timedelta(days=i)).isoformat() for i in range(14)]

rows = []
last_two = []
for d in dates:
    pref = "quick"
    guest_set = set()
    if not availability.empty and d in set(availability["date"]):
        row = availability[availability["date"] == d].iloc[0]
        pref_val = str(row.get("dinner_preference","")).strip()
        if pref_val:
            pref = pref_val
        else:
            pref = "complex" if bool(row.get("meal_prep_day", False)) else "quick"
        if bool(row.get("guest_mode", False)):
            guest_set = set(a.strip() for a in str(row.get("guest_allergens","")).split(",") if a.strip())

    cands = list(all_recipes)
    if guest_set and not guest_safe.empty:
        today_safe = guest_safe[(guest_safe["date"] == d) & (guest_safe["status"].isin(["safe","subbed"]))]
        if not today_safe.empty:
            cands = today_safe["recipe_id"].unique().tolist()

    cands = [r for r in cands if fits_complexity(r, pref)]
    if not cands:
        cands = list(all_recipes)

    cands = [r for r in cands if r not in last_two] or cands
    cands = boost_extras(cands)

    choice = cands[0] if cands else (all_recipes[0] if len(all_recipes)>0 else "veggie_quesadillas")
    rows.append({"date": d, "recipe_id": choice})
    last_two = (last_two + [choice])[-2:]

plan_df = pd.DataFrame(rows)
plan_df.to_csv(DATA / "dated_plan_14days.csv", index=False)
print("Auto-plan completed. Wrote dated_plan_14days.csv")


#!/usr/bin/env python3
import json, math
from pathlib import Path
from datetime import date, datetime, timedelta
import pandas as pd

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
OUTPUTS = BASE / "outputs"

def read_csv(name):
    p = DATA / name
    return pd.read_csv(p) if p.exists() else pd.DataFrame()

def save_csv(df, name):
    (DATA / name).write_text(df.to_csv(index=False), encoding="utf-8")

def build_today_json():
    today = date.today().isoformat()
    availability = read_csv("availability.csv")
    dated = read_csv("dated_plan_14days.csv")
    swaps = read_csv("dinner_swap_suggestions.csv")
    prep = read_csv("prep_schedule.csv")
    lowstock = read_csv("low_stock_alerts.csv")
    shop = read_csv("optimized_shopping_list.csv")
    upcoming = read_csv("expanded_reminders.csv")
    forms = read_csv("forms_todos.csv")

    dinner = {}
    if not dated.empty:
        row = dated[dated["date"] == today]
        if row.empty: row = dated.iloc[[0]]
        dinner = {"recipe_id": row.iloc[0]["recipe_id"], "date": row.iloc[0]["date"]}

    avail_row = {}
    if not availability.empty:
        ar = availability[availability["date"] == today]
        if not ar.empty:
            r = ar.iloc[0].to_dict()
            avail_row = {"who_off": r.get("who_off","none"),
                         "dinner_preference": r.get("dinner_preference",""),
                         "meal_prep_day": bool(r.get("meal_prep_day", False))}

    swap = {}
    if not swaps.empty:
        sr = swaps[swaps["date"] == today]
        if not sr.empty:
            s = sr.iloc[0].to_dict()
            swap = {"planned_recipe": s.get("planned_recipe",""),
                    "planned_complexity": s.get("planned_complexity",""),
                    "preferred_complexity": s.get("preferred_complexity",""),
                    "suggestion": s.get("suggestion","")}

    prep_rows = []
    if not prep.empty:
        prep_rows = prep[prep["prep_date"] == today].to_dict(orient="records")

    low_count = int(len(lowstock)) if not lowstock.empty else 0

    by_store = []
    if not shop.empty:
        shop2 = shop.dropna(subset=["store"])
        if not shop2.empty:
            agg = shop2.groupby("store")["total_cost"].sum().reset_index()
            by_store = agg.to_dict(orient="records")

    next_deadlines = []
    # Add forms as deadlines
    if not forms.empty:
        f2 = forms.copy()
        f2["reminder_date"] = f2["due_date"]
        f2["title"] = f2["title"].fillna("Form Due")
        f2["submit_url"] = f2.get("submit_url","")
        # Only pending/in-progress
        f2 = f2[(f2["status"] != "completed") & f2["reminder_date"].notna()]
        f2 = f2[["title","reminder_date","submit_url"]]
        if upcoming.empty:
            upcoming = f2
        else:
            upcoming = pd.concat([upcoming, f2], ignore_index=True)

    if not upcoming.empty:
        up = upcoming.copy()
        up["reminder_date_dt"] = pd.to_datetime(up["reminder_date"])
        up = up.sort_values("reminder_date_dt").head(5)
        next_deadlines = up[["title","reminder_date","submit_url"]].to_dict(orient="records")

    payload = {
        "today": today,
        "availability": avail_row,
        "dinner": dinner,
        "swap": swap,
        "prep_tasks": prep_rows,
        "alerts": {"low_stock_count": low_count},
        "shopping_by_store": by_store,
        "next_deadlines": next_deadlines
    }
    (DATA / "today.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

def optimize_shopping():
    recipes = read_csv("recipes.csv")
    ri = read_csv("recipe_ingredients.csv")
    adapted = read_csv("adapted_recipe_ingredients.csv")
    allergies = read_csv("allergies.csv")
    plan = read_csv("weekly_plan.csv")
    prices = read_csv("store_prices.csv")
    pantry = read_csv("pantry.csv")
    extras = read_csv("extras.csv")

    # Use adapted ingredients if allergies are active and adapted exists
    use_adapted = (not adapted.empty) and (not allergies.empty) and any(bool(x) for x in allergies.get("active", []))
    ri_use = adapted if use_adapted else ri
    if use_adapted:
        # normalized columns: ensure purchase_unit column exists
        if "purchase_unit" not in ri_use.columns:
            ri_use = ri_use.merge(ri[["recipe_id","ingredient","purchase_unit"]], on=["recipe_id","ingredient"], how="left")

    # compute counts per recipe
    plan_counts = plan.groupby("recipe_id")["count"].sum() if "count" in plan.columns else plan.groupby("recipe_id").size()
    plan_counts = plan_counts.to_dict()

    ri_use = ri_use.copy()
    ri_use["needed_qty"] = ri_use.apply(lambda r: r["qty"] * plan_counts.get(r["recipe_id"], 0), axis=1)
    needs = ri_use.groupby(["ingredient","purchase_unit"], as_index=False)["needed_qty"].sum()

    # Merge extras into pantry (on_hand by purchase_unit)
    if not extras.empty:
        # Create/extend pantry rows for matching ingredient + unit
        pantry = pantry.copy()
        for _, row in extras.iterrows():
            ing = row.get("ingredient"); unit = row.get("purchase_unit"); qty = float(row.get("qty",0) or 0)
            if not ing or not unit or qty <= 0: continue
            idx = (pantry["ingredient"] == ing) & (pantry["on_hand_unit"] == unit)
            if idx.any():
                pantry.loc[idx, "on_hand_qty"] = pantry.loc[idx, "on_hand_qty"].astype(float) + qty
            else:
                pantry = pd.concat([pantry, pd.DataFrame([{
                    "ingredient": ing, "on_hand_qty": qty, "on_hand_unit": unit, "par_level": 0, "track": True
                }])], ignore_index=True)

    # Subtract pantry
    pantry_map = {(row["ingredient"], row["on_hand_unit"]): float(row["on_hand_qty"]) for _, row in pantry.iterrows()} if not pantry.empty else {}
    def after_pantry(r):
        key = (r["ingredient"], r["purchase_unit"])
        return max(0.0, r["needed_qty"] - pantry_map.get(key, 0.0))
    needs["after_pantry_qty"] = needs.apply(after_pantry, axis=1)

    # Pick cheapest store per ingredient/unit
    def pick_best(row):
        ing = row["ingredient"]; unit = row["purchase_unit"]; qty = row["after_pantry_qty"]
        opts = prices[(prices["ingredient"] == ing) & (prices["package_unit"] == unit)]
        if opts.empty:
            return pd.Series({"store": None, "unit_size": None, "price": None, "packages_needed": None, "total_cost": None})
        best = None
        for _, o in opts.iterrows():
            if not o["unit_size"] or o["unit_size"] == 0: 
                continue
            packages = math.ceil(qty / o["unit_size"])
            total = packages * o["price"]
            if best is None or total < best["total"]:
                best = {"store": o["store"], "unit_size": o["unit_size"], "price": o["price"], "packages": packages, "total": total}
        if best is None:
            return pd.Series({"store": None, "unit_size": None, "price": None, "packages_needed": None, "total_cost": None})
        return pd.Series({"store": best["store"], "unit_size": best["unit_size"], "price": best["price"],
                          "packages_needed": best["packages"], "total_cost": round(best["total"],2)})

    opt = needs.join(needs.apply(pick_best, axis=1))
    opt.to_csv(DATA / "optimized_shopping_list.csv", index=False)

    # cost by store
    cost_by = opt.dropna(subset=["store"]).groupby("store")["total_cost"].sum().reset_index()
    cost_by.to_csv(DATA / "cost_by_store.csv", index=False)

if __name__ == "__main__":
    optimize_shopping()
    build_today_json()
    print("Rebuilt optimized shopping list, cost by store, and today.json")

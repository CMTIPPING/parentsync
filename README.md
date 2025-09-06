# 📖 Family Sync – Setup & User Guide

## 1. Install
1. Unzip the bundle anywhere on your computer or home mini PC.  
   Example: `~/family_sync_bundle/`
2. Open a terminal in the `scripts/` folder.  
3. Install requirements (only needed once):  
   ```bash
   pip install -r requirements.txt
   ```

---

## 2. Run the Server
Start the Family Sync server:
```bash
cd /path/to/family_sync_bundle/scripts
uvicorn server:app --reload --port 5057
```

Keep this running while you use the app.  
> Tip: You can make it auto-start with your computer or a Raspberry Pi for “always on” mode.

---

## 3. Open the Dashboard
- **Dashboard:** `http://<your_ip>:5057/web/index.html`  
- **Quick Add (phone/Echo Show friendly):** `http://<your_ip>:5057/web/quick_add.html`

*(Replace `<your_ip>` with your computer’s local IP, e.g. `192.168.1.12`.)*  
You can bookmark these on your phone or Echo Show.

---

## 4. Everyday Use
- **Dashboard:** See today’s dinner, prep tasks, shopping by store, pantry alerts, forms/signups, guest & allergy info.  
- **Quick Add:**  
  - Add extras (off-list items like curry blocks or Costco finds).  
  - Set Guest Mode (date + allergens + guest name).  
  - Toggle allergies (on/off).  
  - Tap **Auto-Plan + Rebuild** to generate a new 14-day meal plan instantly.

---

## 5. Behind the Scenes
- **auto_plan.py** → Creates a 14-day meal plan based on availability, prep days, extras, and guest safety.  
- **ai_adapt.py** → Applies substitutions when allergies are active.  
- **guest_mode.py** → Filters recipes for guest allergies.  
- **build.py** → Recomputes shopping lists (allergy/extras-aware), costs by store, and updates `today.json` for the dashboard.  
- **server.py** → Runs the API + serves the dashboard.

---

## 6. Files You’ll Touch
- `data/pantry.csv` → Track what’s in your pantry.  
- `data/extras.csv` → Auto-filled by Quick Add when you grab off-list items.  
- `data/allergies.csv` → Allergens and their active status.  
- `data/availability.csv` → Who’s home, prep days, guest info.  
- `data/recipes.csv` / `data/recipe_ingredients.csv` → Your recipe library.  
- `outputs/deadlines.ics` → Import into your shared Google Calendar for reminders.

---

## 7. Pro Tips
- Run **Auto-Plan** every time your schedule shifts or guests are added.  
- Import **deadlines.ics** into your shared Google Calendar so reminders show up on your Echo Show.  
- Use **Quick Add** at the store so the pantry + shopping optimizer always reflect reality.  
- Add new recipes once → the system handles allergies, shopping, and planning forever.

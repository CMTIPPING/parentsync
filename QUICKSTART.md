# 🏁 Family Sync – Quick Start (Fridge Edition)

## 1. Install (first time only)
```bash
cd /path/to/family_sync_bundle/scripts
pip install -r requirements.txt
```

## 2. Run the server
```bash
cd /path/to/family_sync_bundle/scripts
uvicorn server:app --reload --port 5057
```

> Leave this running while you use the dashboard.

## 3. Open the app
- **Dashboard:** http://<your_ip>:5057/web/index.html  
- **Quick Add:** http://<your_ip>:5057/web/quick_add.html  

*(Replace `<your_ip>` with your computer’s local IP, e.g. 192.168.1.12)*

---
✅ That’s it — meals, shopping, allergies, and reminders are all on screen!

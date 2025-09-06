
from fastapi import FastAPI, Form
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
import pandas as pd
from pathlib import Path
from datetime import datetime
import subprocess
import json

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
WEB = BASE / "web"
OUTPUTS = BASE / "outputs"

app = FastAPI(title="Family Sync API")

from fastapi.middleware.cors import CORSMiddleware
import os

allowed = os.getenv("ALLOWED_ORIGINS", "*")
allowed_list = [o.strip() for o in allowed.split(",")] if allowed != "*" else ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Serve dashboard static files
app.mount("/web", StaticFiles(directory=str(WEB), html=True), name="web")

def _read_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path) if path.exists() else pd.DataFrame()

def _write_csv(df: pd.DataFrame, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)

@app.get("/", response_class=HTMLResponse)
def root():
    # Simple landing with links
    html = '''<!doctype html>
<html><body style="font-family:system-ui">
<h2>Family Sync</h2>
<p><a href="/web/index.html">Open Dashboard</a></p>
<p><a href="/web/quick_add.html">Quick Add (phone/Echo Show)</a></p>
<p><a href="/api/today">Today JSON</a></p>
</body></html>'''
    return HTMLResponse(content=html)

@app.get("/api/today")
def today_payload():
    p = DATA / "today.json"
    if p.exists():
        return JSONResponse(json.loads(p.read_text()))
    return JSONResponse({"error":"today.json missing"}, status_code=404)

@app.post("/api/extras")
def add_extra(ingredient: str = Form(...),
              purchase_unit: str = Form(...),
              qty: float = Form(...),
              store: str = Form(""),
              note: str = Form("")):
    'Quick add off-list items to extras.csv.'
    extras_path = DATA / "extras.csv"
    df = _read_csv(extras_path)
    import pandas as pd
    new = pd.DataFrame([{
        "ingredient": ingredient.strip(),
        "purchase_unit": purchase_unit.strip(),
        "qty": qty,
        "store": store.strip(),
        "note": note.strip(),
        "date_added": datetime.now().isoformat(timespec="seconds")
    }])
    df = pd.concat([df, new], ignore_index=True)
    _write_csv(df, extras_path)
    return {"ok": True, "added": new.to_dict(orient="records")[0]}

@app.post("/api/allergy/toggle")
def toggle_allergy(allergen: str = Form(...), active: bool = Form(...)):
    p = DATA / "allergies.csv"
    df = _read_csv(p)
    if df.empty or "allergen" not in df.columns:
        return {"ok": False, "error":"allergies.csv missing or invalid"}
    if allergen not in set(df["allergen"].tolist()):
        # add new row
        import pandas as pd
        df = pd.concat([df, pd.DataFrame([{"allergen": allergen, "active": active, "notes": ""}])], ignore_index=True)
    else:
        df.loc[df["allergen"] == allergen, "active"] = active
    _write_csv(df, p)
    return {"ok": True}

@app.post("/api/guest")
def set_guest(date: str = Form(...),
              guest_mode: bool = Form(...),
              guest_allergens: str = Form(""),
              guest_name: str = Form("")):
    p = DATA / "availability.csv"
    df = _read_csv(p)
    if df.empty or "date" not in df.columns:
        return {"ok": False, "error":"availability.csv missing or invalid"}
    idx = df["date"] == date
    if not idx.any():
        return {"ok": False, "error":"date not found in availability.csv"}
    df.loc[idx, "guest_mode"] = guest_mode
    df.loc[idx, "guest_allergens"] = guest_allergens
    df.loc[idx, "guest_name"] = guest_name
    _write_csv(df, p)
    return {"ok": True}

@app.post("/api/regen")
def regen(trigger_guest: bool = Form(True),
          trigger_ai: bool = Form(True),
          trigger_build: bool = Form(True)):
    'Run guest_mode.py, ai_adapt.py, and build.py in sequence.'
    out = {}
    def run(cmd):
        try:
            r = subprocess.run(cmd, cwd=str(BASE / "scripts"), capture_output=True, text=True, timeout=60)
            return {"returncode": r.returncode, "stdout": r.stdout[-5000:], "stderr": r.stderr[-5000:]}
        except Exception as e:
            return {"returncode": 1, "stderr": str(e)}
    if trigger_ai:
        out["ai_adapt"] = run(["python", "ai_adapt.py"])
    if trigger_guest:
        out["guest_mode"] = run(["python", "guest_mode.py"])
    if trigger_build:
        out["build"] = run(["python", "build.py"])
    return out

@app.post("/api/auto_plan")
def auto_plan_and_build():
    import subprocess
    from pathlib import Path
    BASE = Path(__file__).resolve().parent.parent
    r1 = subprocess.run(["python","auto_plan.py"], cwd=str(BASE / "scripts"), capture_output=True, text=True, timeout=60)
    r2 = subprocess.run(["python","guest_mode.py"], cwd=str(BASE / "scripts"), capture_output=True, text=True, timeout=60)
    r3 = subprocess.run(["python","build.py"], cwd=str(BASE / "scripts"), capture_output=True, text=True, timeout=60)
    return {"auto_plan_stdout": r1.stdout[-1000:], "guest_mode_stdout": r2.stdout[-1000:], "build_stdout": r3.stdout[-1000:]}

from fastapi import UploadFile, File, Body
import base64, json

FAMILY_CARD = DATA / "family_card.json"
SIGNATURES_DIR = DATA / "signatures"
UPLOADS_DIR = DATA / "uploads"
FORM_TEMPLATES = DATA / "form_templates"

def _load_family_card():
    return json.loads(FAMILY_CARD.read_text()) if FAMILY_CARD.exists() else {}

@app.get("/api/family_card")
def get_family_card():
    return _load_family_card()

@app.post("/api/family_card")
def set_family_card(payload: dict = Body(...)):
    FAMILY_CARD.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return {"ok": True}

@app.post("/api/signature")
def upload_signature(name: str = Body(...), image_base64: str = Body(...)):
    # image_base64: 'data:image/png;base64,....' or raw base64
    data = image_base64.split(',')[-1]
    img = base64.b64decode(data)
    SIGNATURES_DIR.mkdir(parents=True, exist_ok=True)
    p = SIGNATURES_DIR / f"{name}.png"
    p.write_bytes(img)
    return {"ok": True, "path": str(p)}

@app.post("/api/form_upload")
def upload_form(file: UploadFile = File(...)):
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    dest = UPLOADS_DIR / file.filename
    with dest.open("wb") as f:
        f.write(file.file.read())
    return {"ok": True, "path": str(dest), "hint": "Next step: run forms_autofill.py with a template."}


from fastapi import Body
import pandas as pd

FORMS_TODOS = DATA / "forms_todos.csv"
FORM_TEMPLATES_DIR = DATA / "form_templates"

def _read_df(p): 
    return pd.read_csv(p) if p.exists() else pd.DataFrame()

@app.get("/api/forms/todos")
def list_forms():
    return _read_df(FORMS_TODOS).to_dict(orient="records")

@app.post("/api/forms/todos")
def upsert_form(item: dict = Body(...)):
    df = _read_df(FORMS_TODOS)
    if df.empty:
        df = pd.DataFrame([item])
    else:
        # upsert by id
        if "id" in item and (df["id"] == item["id"]).any():
            idx = df["id"] == item["id"]
            for k,v in item.items():
                df.loc[idx, k] = v
        else:
            df = pd.concat([df, pd.DataFrame([item])], ignore_index=True)
    df.to_csv(FORMS_TODOS, index=False)
    return {"ok": True}

@app.post("/api/forms/complete")
def complete_form(payload: dict = Body(...)):
    fid = payload.get("id")
    path = payload.get("filled_pdf_path","")
    df = _read_df(FORMS_TODOS)
    if df.empty or "id" not in df.columns: 
        return {"ok": False, "error":"forms_todos.csv missing or invalid"}
    if not (df["id"] == fid).any():
        return {"ok": False, "error":"form id not found"}
    df.loc[df["id"] == fid, "status"] = "completed"
    if path:
        df.loc[df["id"] == fid, "filled_pdf_path"] = path
    df.to_csv(FORMS_TODOS, index=False)
    return {"ok": True}

@app.get("/api/forms/templates")
def list_templates():
    out = []
    if FORM_TEMPLATES_DIR.exists():
        for p in FORM_TEMPLATES_DIR.glob("*.json"):
            out.append({"id": p.stem, "path": str(p)})
    return out


from fastapi import Body
import json

@app.post("/api/forms/autofill")
def forms_autofill(payload: dict = Body(...)):
    """Stub: combine template + family card; write a JSON 'filled' file and return its path.
    payload: {template_id: str, child_index: int, signature_id: str} """
    card = json.loads((DATA / "family_card.json").read_text())
    tmpl_path = DATA / "form_templates" / f"{payload.get('template_id','')}.json"
    if not tmpl_path.exists():
        return {"ok": False, "error": "template not found"}
    tmpl = json.loads(tmpl_path.read_text())
    # very simple resolver
    def get(d, path):
        cur = d
        for part in path.replace(']','').split('.'):
            if '[' in part:
                k, idx = part.split('[')
                cur = cur.get(k, [])
                cur = cur[int(idx)] if len(cur)>int(idx) else {}
            else:
                cur = cur.get(part, '')
        return cur
    filled = {}
    for field, meta in tmpl.get("fields", {}).items():
        filled[field] = get(card, meta.get("source",""))
    # attach signature hint
    filled["_signature"] = {"signature_id": payload.get("signature_id",""), "position": tmpl.get("signature", {})}
    outp = DATA / "uploads" / f"filled_{payload.get('template_id')}.json"
    outp.write_text(json.dumps(filled, indent=2), encoding="utf-8")
    return {"ok": True, "path": str(outp)}


from fastapi import Body
from fastapi.responses import FileResponse
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader
from pypdf import PdfReader, PdfWriter
import io, os

@app.post("/api/forms/autofill_pdf")
def forms_autofill_pdf(payload: dict = Body(...)):
    """Generate a filled PDF using a template mapping and optional background PDF.
    payload: {template_id: str, child_index: int, signature_id: str}
    """
    template_id = payload.get("template_id","")
    child_index = int(payload.get("child_index", 0) or 0)
    signature_id = payload.get("signature_id","")
    tmpl_json = DATA / "form_templates" / f"{template_id}.json"
    if not tmpl_json.exists():
        return {"ok": False, "error":"template json not found"}
    tmpl = json.loads(tmpl_json.read_text())
    card = json.loads((DATA / "family_card.json").read_text())
    # simple resolver
    def get(d, path):
        cur = d
        for part in path.replace(']','').split('.'):
            if '[' in part:
                k, idx = part.split('[')
                cur = cur.get(k, [])
                try:
                    cur = cur[int(idx)]
                except Exception:
                    cur = {}
            else:
                cur = cur.get(part, '')
        return cur

    # Build overlay PDF in memory
    packet = io.BytesIO()
    can = rl_canvas.Canvas(packet, pagesize=letter)
    width, height = letter
    fields = tmpl.get("fields", {})
    y_cursor = height - 72  # fallback layout if no coords
    for name, meta in fields.items():
        val = get(card, meta.get("source",""))
        # If coordinates provided, use them; else dump as simple labeled list
        x = meta.get("x"); y = meta.get("y")
        if x is not None and y is not None:
            can.setFont("Helvetica", 10)
            can.drawString(float(x), float(y), str(val))
        else:
            can.setFont("Helvetica-Bold", 10)
            can.drawString(54, y_cursor, f"{name}:")
            can.setFont("Helvetica", 10)
            can.drawString(180, y_cursor, str(val))
            y_cursor -= 14
    # signature
    sig_meta = tmpl.get("signature", {})
    sig_file = DATA / "signatures" / f"{signature_id}.png"
    if sig_file.exists():
        try:
            img = ImageReader(str(sig_file))
            sx = float(sig_meta.get("x", 420))
            sy = float(sig_meta.get("y", 80))
            can.drawImage(img, sx, sy, width=180, height=50, mask='auto')  # scaled signature
        except Exception:
            pass
    can.showPage()
    can.save()
    packet.seek(0)
    overlay_pdf = PdfReader(packet)

    # If a background PDF exists, merge; else just return overlay
    bg_pdf_path = DATA / "form_templates" / f"{template_id}.pdf"
    out_writer = PdfWriter()
    if bg_pdf_path.exists():
        bg = PdfReader(str(bg_pdf_path))
        num_pages = max(len(bg.pages), len(overlay_pdf.pages))
        for i in range(num_pages):
            base_page = bg.pages[i] if i < len(bg.pages) else bg.pages[0]
            overlay_page = overlay_pdf.pages[i] if i < len(overlay_pdf.pages) else overlay_pdf.pages[0]
            base_page.merge_page(overlay_page)
            out_writer.add_page(base_page)
    else:
        for p in overlay_pdf.pages:
            out_writer.add_page(p)

    filled_dir = DATA / "filled_pdfs"
    filled_dir.mkdir(parents=True, exist_ok=True)
    out_path = filled_dir / f"filled_{template_id}.pdf"
    with open(out_path, "wb") as f:
        out_writer.write(f)

    # Optionally mark a matching todo as having a filled_pdf_path
    todos_path = DATA / "forms_todos.csv"
    if todos_path.exists():
        import pandas as pd
        df = pd.read_csv(todos_path)
        if "template_id" in df.columns and (df["template_id"] == template_id).any():
            df.loc[df["template_id"] == template_id, "filled_pdf_path"] = str(out_path)
            df.to_csv(todos_path, index=False)

    return {"ok": True, "path": str(out_path)}

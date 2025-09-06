#!/usr/bin/env python3
"""Stub: Read a form template and family_card.json, and (in future) write a filled PDF.
Planned stack: pdfplumber/pypdf for reading/writing, reportlab for overlay text, pytesseract for OCR when no template exists.
"""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
TEMPLATES = DATA / "form_templates"

def get(d, path):
    # path like children[0].name
    cur = d
    for part in path.replace(']','').split('.'):
        if '[' in part:
            k, idx = part.split('[')
            cur = cur.get(k, [])
            cur = cur[int(idx)] if len(cur)>int(idx) else {}
        else:
            cur = cur.get(part, '')
    return cur

def fill_example():
    card = json.loads((DATA/'family_card.json').read_text())
    tmpl = json.loads((TEMPLATES/'school_emergency_card_v1.json').read_text())
    out = {}
    for field, meta in tmpl['fields'].items():
        out[field] = get(card, meta['source'])
    print('Example filled fields:')
    for k,v in out.items():
        print(f'- {k}: {v}')
    print('Signature placeholder:', tmpl.get('signature', {}))

if __name__ == '__main__':
    fill_example()

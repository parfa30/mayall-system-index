#!/usr/bin/env python3
"""
Mayall / DESI systems site — local Flask server.

Usage:
    pip install flask gspread google-auth   # first time only
    python3 server.py
    open http://localhost:8080

Google Sheets setup:
    1. Create a GCP project and enable the Google Sheets API.
    2. Create a service account, download its JSON key as google_credentials.json
       and place it in this directory.
    3. Import data.csv and drawings.csv into separate Google Sheets.
    4. Share each sheet with the service account email (Editor access).
    5. Paste the spreadsheet IDs into sheets_config.json.
    The server falls back to local CSV files if sheets is not configured.
"""

import csv
import io
import json
import os
import re
import time
from flask import Flask, send_from_directory, request, jsonify, abort

try:
    import gspread
    from google.oauth2.service_account import Credentials
    _GSPREAD_AVAILABLE = True
except ImportError:
    _GSPREAD_AVAILABLE = False

BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
CONTENT_DIR = os.path.join(BASE_DIR, 'content')

app = Flask(__name__)

# ── Google Sheets helpers ──────────────────────────────────────────────────────
_SCOPES       = ['https://www.googleapis.com/auth/spreadsheets']
_CREDS_FILE   = os.path.join(BASE_DIR, 'google_credentials.json')
_CONFIG_FILE  = os.path.join(BASE_DIR, 'sheets_config.json')
_CACHE_TTL    = 300   # seconds before re-fetching from Sheets
_sheet_cache: dict = {}   # {(sheet_id, tab): (csv_text, timestamp)}
_gc = None            # cached gspread client


def _sheets_config() -> dict:
    if os.path.exists(_CONFIG_FILE):
        with open(_CONFIG_FILE, encoding='utf-8') as f:
            return json.load(f)
    return {}


def _gspread_client():
    global _gc
    if _gc is not None:
        return _gc
    if not _GSPREAD_AVAILABLE or not os.path.exists(_CREDS_FILE):
        return None
    creds = Credentials.from_service_account_file(_CREDS_FILE, scopes=_SCOPES)
    _gc = gspread.authorize(creds)
    return _gc


def _sheet_as_csv(sheet_id: str, tab: str) -> str | None:
    """Return the named worksheet of *sheet_id* as a CSV string, cached."""
    key = (sheet_id, tab)
    now = time.monotonic()
    if key in _sheet_cache:
        text, ts = _sheet_cache[key]
        if now - ts < _CACHE_TTL:
            return text
    gc = _gspread_client()
    if gc is None:
        return None
    try:
        ws = gc.open_by_key(sheet_id).worksheet(tab)
        rows = ws.get_all_values()
    except Exception as exc:
        print(f'  [sheets] error reading {sheet_id!r} tab {tab!r}: {exc}')
        return None
    buf = io.StringIO()
    csv.writer(buf).writerows(rows)
    text = buf.getvalue()
    _sheet_cache[key] = (text, now)
    return text


def _invalidate_cache(sheet_id: str, tab: str):
    _sheet_cache.pop((sheet_id, tab), None)


def _read_local_csv(filename: str) -> str:
    path = os.path.join(BASE_DIR, filename)
    with open(path, encoding='utf-8', errors='replace') as f:
        return f.read()


# ── Google Sheets data endpoints ───────────────────────────────────────────────
@app.route('/api/data')
def get_data():
    cfg = _sheets_config()
    sid = cfg.get('spreadsheet_id', '')
    if sid:
        text = _sheet_as_csv(sid, cfg.get('data_tab', 'data'))
        if text is not None:
            return text, 200, {'Content-Type': 'text/csv; charset=utf-8'}
    return _read_local_csv('data.csv'), 200, {'Content-Type': 'text/csv; charset=utf-8'}


@app.route('/api/drawings')
def get_drawings():
    cfg = _sheets_config()
    sid = cfg.get('spreadsheet_id', '')
    if sid:
        text = _sheet_as_csv(sid, cfg.get('drawings_tab', 'drawings'))
        if text is not None:
            return text, 200, {'Content-Type': 'text/csv; charset=utf-8'}
    return _read_local_csv('drawings.csv'), 200, {'Content-Type': 'text/csv; charset=utf-8'}

# ── Slug validation ────────────────────────────────────────────────────────────
_SLUG_RE = re.compile(r'^[a-z0-9-]+$')

def _content_path(system_id: str, slug: str) -> str | None:
    """Return the resolved absolute path, or None if inputs are invalid."""
    if not _SLUG_RE.match(system_id) or not _SLUG_RE.match(slug):
        return None
    path = os.path.realpath(os.path.join(CONTENT_DIR, system_id, slug + '.html'))
    # Guard against path traversal
    if not path.startswith(os.path.realpath(CONTENT_DIR) + os.sep):
        return None
    return path


# ── Content API ────────────────────────────────────────────────────────────────
@app.route('/api/content/<system_id>/<slug>', methods=['GET'])
def get_content(system_id, slug):
    path = _content_path(system_id, slug)
    if path is None:
        abort(400)
    if not os.path.exists(path):
        abort(404)
    with open(path, encoding='utf-8') as f:
        return f.read(), 200, {'Content-Type': 'text/html; charset=utf-8'}


@app.route('/api/content/<system_id>/<slug>', methods=['POST'])
def save_content(system_id, slug):
    path = _content_path(system_id, slug)
    if path is None:
        abort(400)
    html = request.get_data(as_text=True)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(html)
    return jsonify({'ok': True})


# ── Owner API — writes to Google Sheets or local data.csv ─────────────────────
@app.route('/api/owner/<system_id>/<subsystem_id>', methods=['POST'])
def update_owner(system_id, subsystem_id):
    owner = request.get_data(as_text=True).strip()

    cfg = _sheets_config()
    sheet_id = cfg.get('spreadsheet_id', '')
    data_tab  = cfg.get('data_tab', 'data')
    if sheet_id:
        gc = _gspread_client()
        if gc:
            try:
                ws = gc.open_by_key(sheet_id).worksheet(data_tab)
                rows = ws.get_all_values()
                headers = rows[0] if rows else []
                try:
                    sys_col  = headers.index('system_id')  + 1
                    sub_col  = headers.index('subsystem_id') + 1
                    own_col  = headers.index('owner')      + 1
                except ValueError:
                    abort(500)
                updated = False
                for i, row in enumerate(rows[1:], start=2):
                    if (len(row) >= max(sys_col, sub_col) and
                            row[sys_col - 1].strip() == system_id and
                            row[sub_col - 1].strip() == subsystem_id):
                        ws.update_cell(i, own_col, owner)
                        updated = True
                        break
                if not updated:
                    abort(404)
                _invalidate_cache(sheet_id, data_tab)
                return jsonify({'ok': True})
            except Exception as exc:
                print(f'  [sheets] write error: {exc}')
                abort(500)

    # Fallback: write to local data.csv
    data_csv = os.path.join(BASE_DIR, 'data.csv')
    rows = []
    updated = False
    with open(data_csv, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        for row in reader:
            if row['system_id'].strip() == system_id and \
               row['subsystem_id'].strip() == subsystem_id:
                row['owner'] = owner
                updated = True
            rows.append(row)

    if not updated:
        abort(404)

    with open(data_csv, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    return jsonify({'ok': True})


# ── Links API — appends / removes rows in links.csv ───────────────────────────
LINKS_CSV = os.path.join(BASE_DIR, 'links.csv')
LINKS_FIELDS = ['system_id', 'subsystem_id', 'title', 'url', 'description']

def _read_links():
    if not os.path.exists(LINKS_CSV):
        return []
    with open(LINKS_CSV, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))

def _write_links(rows):
    with open(LINKS_CSV, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=LINKS_FIELDS)
        writer.writeheader()
        writer.writerows(rows)

@app.route('/api/links/<system_id>/<subsystem_id>', methods=['POST'])
def add_link(system_id, subsystem_id):
    data = request.get_json(force=True)
    title = (data.get('title') or '').strip()
    url   = (data.get('url')   or '').strip()
    desc  = (data.get('description') or '').strip()
    if not title or not url:
        abort(400)
    rows = _read_links()
    rows.append({'system_id': system_id, 'subsystem_id': subsystem_id,
                 'title': title, 'url': url, 'description': desc})
    _write_links(rows)
    return jsonify({'ok': True})

@app.route('/api/links/<system_id>/<subsystem_id>', methods=['DELETE'])
def delete_link(system_id, subsystem_id):
    url = request.args.get('url', '').strip()
    if not url:
        abort(400)
    rows = _read_links()
    new_rows = [r for r in rows if not (
        r['system_id'] == system_id and
        r['subsystem_id'] == subsystem_id and
        r['url'] == url
    )]
    _write_links(new_rows)
    return jsonify({'ok': True})


# ── Static files ───────────────────────────────────────────────────────────────
@app.route('/')
def index():
    return send_from_directory(BASE_DIR, 'mayall_desi_systems_diagram.html')

@app.route('/<path:filename>')
def static_files(filename):
    return send_from_directory(BASE_DIR, filename)


# ── Slug helper ───────────────────────────────────────────────────────────────
def _slugify(s: str) -> str:
    return re.sub(r'^-|-$', '', re.sub(r'[^a-z0-9]+', '-', s.lower()))


# ── Consistency check ─────────────────────────────────────────────────────────
def check_consistency():
    """
    Compare data.csv subsystems against content/ files and drawings.csv entries.
    Prints a report; returns True if everything is clean.
    """
    data_csv  = os.path.join(BASE_DIR, 'data.csv')
    draw_csv  = os.path.join(BASE_DIR, 'drawings.csv')

    # Build expected (system_id, subsystem_id) -> subsystem_name from data.csv
    expected = {}   # (system_id, subsystem_id) -> subsystem_name
    with open(data_csv, newline='', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            sid    = row['system_id'].strip()
            sub_id = row['subsystem_id'].strip()
            sub_nm = row['subsystem_name'].strip()
            if sid and sub_id:
                expected[(sid, sub_id)] = sub_nm

    ok = True

    # ── 1. Content files with no matching data.csv entry ──────────────────────
    orphaned = []
    for sid in os.listdir(CONTENT_DIR):
        sid_dir = os.path.join(CONTENT_DIR, sid)
        if not os.path.isdir(sid_dir):
            continue
        for fname in os.listdir(sid_dir):
            if not fname.endswith('.html'):
                continue
            sub_id = fname[:-5]
            if sub_id == 'overview':
                continue
            if (sid, sub_id) not in expected:
                orphaned.append(f'  content/{sid}/{fname}')

    # ── 2. data.csv subsystems with no content file ───────────────────────────
    missing = []
    for (sid, sub_id), sub_nm in sorted(expected.items()):
        path = os.path.join(CONTENT_DIR, sid, sub_id + '.html')
        if not os.path.exists(path):
            missing.append(f'  content/{sid}/{sub_id}.html  ← "{sub_nm}"')

    # ── 3. drawings.csv entries with no matching data.csv row ─────────────────
    bad_drawings = []
    if os.path.exists(draw_csv):
        with open(draw_csv, newline='', encoding='utf-8', errors='replace') as f:
            for i, row in enumerate(csv.DictReader(f), start=2):
                sid    = row.get('system_id', '').strip()
                sub_id = row.get('subsystem_id', '').strip()
                if not sid and not sub_id:
                    continue
                if (sid, sub_id) not in expected:
                    bad_drawings.append(
                        f'  row {i}: system_id="{sid}"  subsystem_id="{sub_id}"'
                    )

    # ── Report ────────────────────────────────────────────────────────────────
    print()
    if orphaned:
        ok = False
        print('ORPHANED content files (no matching subsystem in data.csv):')
        print('\n'.join(orphaned))
        print()
    if missing:
        print('MISSING content files (subsystem in data.csv but no file yet):')
        print('\n'.join(missing))
        print()
    if bad_drawings:
        ok = False
        print('BAD drawings.csv entries (system_id/subsystem not in data.csv):')
        print('\n'.join(bad_drawings))
        print()
    if ok and not missing:
        print('All good — data.csv, content/, and drawings.csv are consistent.')
    elif ok:
        print(f'OK — {len(missing)} subsystem(s) have no content file yet (normal if not written).')
    print()
    return ok


# ── Sync from Google Sheets → local CSV ───────────────────────────────────────
def sync_from_sheets():
    """Pull data.csv and drawings.csv from Google Sheets and overwrite local files."""
    cfg = _sheets_config()
    sheet_id = cfg.get('spreadsheet_id', '')
    if not sheet_id:
        print('ERROR: no spreadsheet_id in sheets_config.json')
        return False

    gc = _gspread_client()
    if gc is None:
        print('ERROR: could not connect to Google Sheets (check google_credentials.json and gspread install)')
        return False

    ok = True
    for local_file, tab_key, tab_default in [
        ('data.csv',     'data_tab',     'data'),
        ('drawings.csv', 'drawings_tab', 'drawings'),
    ]:
        tab  = cfg.get(tab_key, tab_default)
        text = _sheet_as_csv(sheet_id, tab)
        if text is None:
            print(f'  ERROR: could not read tab "{tab}" — {local_file} not updated')
            ok = False
            continue
        path = os.path.join(BASE_DIR, local_file)
        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.write(text)
        print(f'  synced {local_file} ← Sheets tab "{tab}"')

    return ok


# ── Entry point ────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    import sys
    if '--check' in sys.argv:
        check_consistency()
        sys.exit(0)

    if '--sync' in sys.argv:
        success = sync_from_sheets()
        sys.exit(0 if success else 1)

    check_consistency()   # always run on startup as a heads-up
    print('  Mayall / DESI systems site')
    print('  http://localhost:8080')
    cfg = _sheets_config()
    if cfg.get('spreadsheet_id'):
        gc = _gspread_client()
        if gc is None:
            print('  [sheets] WARNING: spreadsheet_id configured but google_credentials.json not found or gspread not installed.')
        else:
            print(f'  [sheets] spreadsheet → {cfg["spreadsheet_id"]}')
            print(f'  [sheets] data tab    → {cfg.get("data_tab", "data")}')
            print(f'  [sheets] drawings tab→ {cfg.get("drawings_tab", "drawings")}')
    else:
        print('  [sheets] Using local CSV files (no spreadsheet_id in sheets_config.json)')
    print()
    app.run(port=8080, debug=True, use_reloader=True)

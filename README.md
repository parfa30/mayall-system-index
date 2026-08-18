# Mayall Observatory & DESI Systems

A local web app for browsing and documenting the Mayall telescope and DESI instrument systems. It provides a clickable systems diagram, per-subsystem detail pages, and a searchable drawings index.

## Quick start

**Requirements:** Python 3.9 or later

```bash
# 1. Clone the repo
git clone <repo-url>
cd <repo-directory>

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the server
python3 server.py
```

Then open **http://localhost:8080** in your browser.

## What's included

| File / folder | Purpose |
|---|---|
| `mayall_desi_systems_diagram.html` | Landing page — clickable SVG diagram |
| `system.html` | Per-system landing page with subsystem table |
| `subsystem.html` | Per-subsystem detail page (editable content) |
| `subsystems.html` | Searchable index of all subsystems |
| `drawings.html` | Searchable index of all drawings |
| `data.csv` | Systems and subsystems (id, name, owner) |
| `drawings.csv` | Drawing list (number, filename, description, status, link) |
| `links.csv` | Per-subsystem reference links (auto-managed by the app) |
| `content/` | Per-subsystem HTML content, saved by the in-browser editor |
| `loader.js` | Shared JS for parsing CSV data |
| `server.py` | Flask server |

## Editing content

Each subsystem page has an **Edit** button that opens an in-browser HTML editor. Saving writes the content to `content/<system_id>/<subsystem_id>.html` on disk via the Flask server. These files can be committed to the repo like any other file.

## Data files

`data.csv` and `drawings.csv` are the source of truth for systems, subsystems, and drawings. Edit them directly in a spreadsheet app or text editor. The server reads them on every request, so changes are reflected immediately without a restart.

### Google Sheets integration (optional)

The server can sync `data.csv` and `drawings.csv` from Google Sheets instead of local files. To set this up:

1. Create a GCP project and enable the **Google Sheets API**.
2. Create a service account and download its JSON key as `google_credentials.json` in this directory. (This file is excluded from git — do not commit it.)
3. Share the spreadsheet with the service account email (Editor access).
4. Put `data.csv` and `drawings.csv` content on separate tabs within the same spreadsheet, then add the spreadsheet ID and tab names to `sheets_config.json`:

```json
{
  "spreadsheet_id": "your-spreadsheet-id",
  "data_tab": "data",
  "drawings_tab": "drawings"
}
```

If `sheets_config.json` has no `spreadsheet_id` or `google_credentials.json` is missing, the server falls back to the local CSV files automatically.

"""Builds the static birthday page dist/index.html.

Meant to run once a day as a scheduled task. Reads the Members file from the
newest subfolder (pattern YYYY-MM-DD_HHmmss) and writes ONE HTML file with data,
CSS, JavaScript, fonts and logo embedded, so it opens directly from disk (file://)
or from any web server. The page computes ages with the current date when opened.

Afterwards it uploads the page via sftp (upload.py) and e-mails today's birthdays
(birthday_mail.py). Both read config.ini, see config.example.ini.

Usage: python build.py [output file] [--no-upload] [--date YYYY-MM-DD] [--mail-preview FILE]
"""
from __future__ import annotations

import argparse
import configparser
import base64
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path

import openpyxl

import birthday_mail
import upload

BASE = Path(__file__).resolve().parent
SRC = BASE / "static"
FOLDER_RE = re.compile(r"^\d{4}-\d{2}-\d{2}_\d{6}$")
MIME = {".ttf": "font/ttf", ".otf": "font/otf", ".png": "image/png"}


def data_dir() -> Path:
    """Folder holding the export subfolders: [data] dir in config.ini, else the script's folder."""
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.read(BASE / "config.ini", encoding="utf-8")
    d = Path(cfg.get("data", "dir", fallback=str(BASE)))
    if not d.is_dir():
        raise FileNotFoundError(f"Data folder {d} does not exist (check [data] dir in config.ini).")
    return d


def newest_members_file(base: Path | None = None) -> Path:
    base = base or data_dir()
    folders = sorted(p for p in base.iterdir() if p.is_dir() and FOLDER_RE.match(p.name))
    if not folders:
        raise FileNotFoundError("No subfolder matching YYYY-MM-DD_HHmmss found.")
    files = sorted(folders[-1].glob("Members-*.xlsx"))
    if not files:
        raise FileNotFoundError(f"No Members-*.xlsx in {folders[-1].name}.")
    return files[0]


def as_bool(v):
    """Excel export stores booleans as the text "True"/"False"; accept real booleans too."""
    if v is None or isinstance(v, bool):
        return v
    s = str(v).strip().lower()
    return True if s == "true" else False if s == "false" else None


def load_members(path: Path) -> list[dict]:
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = wb.active.iter_rows(values_only=True)
    header = next(rows)

    def text(v):
        return None if v is None or str(v).strip() == "" else str(v).strip()

    members = []
    for row in rows:
        r = dict(zip(header, row))
        if as_bool(r["Aktiv"]) is not True:
            continue
        born = r["Geburtsdatum"]
        members.append({
            "vorname": text(r["Vorname"]),
            "nachname": text(r["Nachname"]),
            "geburtsdatum": born.strftime("%Y-%m-%d") if isinstance(born, (datetime, date)) else text(born),
            "guertel": text(r["Gürtel"]),
            "maennlich": as_bool(r["Männlich"]),
        })
    wb.close()
    return members


def data_uri(path: Path) -> str:
    return f"data:{MIME[path.suffix]};base64,{base64.b64encode(path.read_bytes()).decode()}"


def inline_css(href: str) -> str:
    css_path = SRC / href
    css = css_path.read_text(encoding="utf-8")
    # url("fonts/x.otf") relative to the CSS file -> data: URI
    css = re.sub(r'url\("([^"]+)"\)', lambda m: f'url("{data_uri(css_path.parent / m.group(1))}")', css)
    return f"<style>\n{css}</style>"


def inline_js() -> str:
    logic = (SRC / "logic.mjs").read_text(encoding="utf-8").replace("export ", "")
    app = re.sub(r'^import .*?;\n', "", (SRC / "app.mjs").read_text(encoding="utf-8"), flags=re.M)
    return f'<script type="module">\n{logic}\n{app}</script>'


def build(out: Path) -> dict:
    src = newest_members_file()
    payload = {
        "quelle": f"{src.parent.name}/{src.name}",
        "erstellt": datetime.now().strftime("%d.%m.%Y %H:%M"),
        "mitglieder": load_members(src),
    }
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")

    html = (SRC / "index.html").read_text(encoding="utf-8")
    html = re.sub(r'<link rel="stylesheet" href="([^"]+)">', lambda m: inline_css(m.group(1)), html)
    html = re.sub(r'src="(ds/[^"]+\.png)"', lambda m: f'src="{data_uri(SRC / m.group(1))}"', html)
    html = html.replace(
        '<script type="module" src="app.mjs"></script>',
        f'<script type="application/json" id="daten">{data}</script>\n{inline_js()}',
    )

    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    tmp.write_text(html, encoding="utf-8")
    tmp.replace(out)  # atomic: an open browser never sees a half-written file
    print(f"Wrote {out} ({len(payload['mitglieder'])} active members from {payload['quelle']})")
    return payload


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Build the birthday page, upload it and e-mail today's birthdays.")
    ap.add_argument("out", nargs="?", type=Path, default=BASE / "dist" / "index.html")
    ap.add_argument("--no-upload", action="store_true", help="only build locally, skip the upload")
    ap.add_argument("--date", type=date.fromisoformat, default=date.today(), help="pretend today is this date (for testing the e-mail)")
    ap.add_argument("--mail-preview", type=Path, help="write the e-mail HTML to this file instead of sending it")
    args = ap.parse_args()
    payload = build(args.out)  # page first, so upload or mail problems never block it

    # Upload and mail are independent: try both, then fail the run if either failed
    # so the scheduled task reports an error.
    steps = [("e-mail", lambda: birthday_mail.notify(payload["mitglieder"], payload["quelle"], args.date, args.mail_preview))]
    if not args.no_upload:
        steps.insert(0, ("upload", lambda: upload.upload([args.out])))
    failed = []
    for label, step in steps:
        try:
            step()
        except Exception as e:
            print(f"ERROR in {label}: {e}", file=sys.stderr)
            failed.append(label)
    if failed:
        sys.exit(1)

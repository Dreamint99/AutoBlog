"""Upsert the embassy-links snippet (global scope) and purge LiteSpeed."""
import base64
import os
import sys
from pathlib import Path

import requests

BASE = os.environ["PROBASHIINFO_WP_URL"].rstrip("/")
AUTH = base64.b64encode(
    f"{os.environ['PROBASHIINFO_WP_USER']}:{os.environ['PROBASHIINFO_WP_APP_PASSWORD']}".encode()
).decode()
H = {"Authorization": f"Basic {AUTH}", "User-Agent": "AutoBlog/1.0"}
API = f"{BASE}/wp-json/code-snippets/v1/snippets"
NAME = "Probashiinfo embassy directory links"
FILE = Path(__file__).resolve().parent / "wp_snippets/probashiinfo-embassy-links.php"


def snippets() -> list:
    out, page = [], 1
    while True:
        r = requests.get(API, headers=H, timeout=60, params={"per_page": 100, "page": page})
        if r.status_code == 400 and page > 1:
            break
        r.raise_for_status()
        rows = r.json()
        out += rows
        if len(rows) < 100 or page >= 10:
            break
        page += 1
    return out


def main() -> None:
    code = FILE.read_text(encoding="utf-8")
    if code.startswith("<?php"):
        code = code[5:].lstrip()
    items = snippets()
    ex = next((x for x in items if x.get("name") == NAME), None)
    body = {"name": NAME, "code": code, "scope": "global", "active": True}
    url = f"{API}/{ex['id']}" if ex else API
    r = requests.post(url, headers=H, json=body, timeout=90)
    ident = (r.json().get("id"), r.json().get("active"), r.json().get("scope")) if r.ok else r.text[:400]
    print("upsert", NAME, r.status_code, ident)
    r.raise_for_status()
    data = r.json()
    sid = data.get("id")
    if sid and not data.get("active"):
        a = requests.post(f"{API}/{sid}/activate", headers=H, timeout=60)
        print("activate", a.status_code, "ok" if a.ok else a.text[:200])
        a.raise_for_status()
    p = requests.post(f"{BASE}/wp-json/pi-emb/v1/purge", headers=H, timeout=90)
    print("purge", p.status_code, p.text[:200] if p.text else "")
    if p.status_code >= 400:
        # Snippet may not be loaded on this request yet; retry once.
        p2 = requests.post(f"{BASE}/wp-json/pi-emb/v1/purge", headers=H, timeout=90)
        print("purge-retry", p2.status_code, p2.text[:200] if p2.text else "")
        p2.raise_for_status()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("error:", type(e).__name__, str(e)[:300], file=sys.stderr)
        sys.exit(1)

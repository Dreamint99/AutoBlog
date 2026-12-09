#!/usr/bin/env python3
"""coloursofbangladesh.com বাজারদর: OCR the scanned TCB daily price PDFs and post them to the site.

TCB switched from XLSX/text-PDF to photo-scanned PDFs on 7 Dec 2026 (the Worker's own parser, src/tcbpdf.ts, cannot read pixels).
Flow: GET {SITE}/api/bazar-pending  -> days TCB listed as PDF that the site has not stored
      download the PDF -> tcb_ocr.py (tesseract + every row checked against the printed change-% columns)
      POST {SITE}/api/bazar-ingest  (the Worker re-checks: row count, last-day sanity, never overwrites a stored day)
Env: SITE (https://coloursofbangladesh.com), INGEST_TOKEN.  Flags: --dry (no POST), --pending-file x.json (offline test).
"""
import os, sys, json, re, urllib.request, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tcb_ocr

SITE = (os.environ.get("SITE") or "https://coloursofbangladesh.com").rstrip("/")
TOKEN = os.environ.get("INGEST_TOKEN", "")
UA = "ColoursOfBangladeshBot/1.0 (+https://coloursofbangladesh.com/bazar)"
ALIAS = {"আলু (নতুন/পুরাতন)": "আলু (পুরাতন)"}   # TCB's xlsx and pdf spell a few products differently

def api(path, body=None):
    req = urllib.request.Request(SITE + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"authorization": f"Bearer {TOKEN}", "content-type": "application/json", "user-agent": UA},
                                 method="POST" if body is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try: return e.code, json.loads(e.read() or b"{}")
        except Exception: return e.code, {}

def norm(s): return re.sub(r"[\s]+", "", s or "")

def remap(ref, latest_rows):
    """use the product keys the site already stores (latest day), so history and charts stay continuous"""
    by = {(norm(r["name"]), norm(r["unit"])): r for r in latest_rows}
    out, used = [], set()
    for r in ref:
        n = ALIAS.get(r["name"], r["name"])
        m = by.get((norm(n), norm(r["unit"])))
        if not m:
            c = [x for k, x in by.items() if k[1] == norm(r["unit"]) and k[0].startswith(norm(n)) and x["key"] not in used]
            m = c[0] if len(c) == 1 else None
        if m and m["key"] not in used:
            used.add(m["key"]); out.append({"key": m["key"], "name": m["name"], "unit": m["unit"], "cat": m.get("cat") or r["cat"]})
        else:
            out.append(dict(r))
    return out

def main():
    dry = "--dry" in sys.argv
    pf = sys.argv[sys.argv.index("--pending-file") + 1] if "--pending-file" in sys.argv else None
    if pf: pend = json.load(open(pf))
    else:
        st, pend = api("/api/bazar-pending")
        if st != 200: sys.exit(f"pending: HTTP {st} {pend}")
    items = sorted(pend.get("items", []), key=lambda i: i["day"])
    print("pending:", [i["day"] for i in items])
    if not items: return
    base = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rows-ref.json")))
    latest = (pend.get("latest") or {}).get("rows") or []
    ref = remap(base, latest)
    prev = {r["key"]: [r["lo"], r["hi"]] for r in latest}
    failed = 0
    for it in items:
        day, url = it["day"], it["url"]
        print("==", day, url.split("/")[-1])
        req = urllib.request.Request(url, headers={"user-agent": UA})
        pdf = tempfile.mktemp(suffix=".pdf")
        with urllib.request.urlopen(req, timeout=120) as r: open(pdf, "wb").write(r.read())
        h = (pend.get("hist") or {}).get(day) or {}
        res = tcb_ocr.process(pdf, ref, prev=prev, hist=h)
        print(f"   scan rows {res['scan_rows']}, accepted {len(res['rows'])}, date read {res['day']}")
        for p in res["problems"]: print("   -", p[:200])
        if res["day"] != day: print(f"   !! date on the scan ({res['day']}) != listing ({day}); not posting"); failed += 1; continue
        if len(res["rows"]) < 0.85 * len(ref): print(f"   !! only {len(res['rows'])} of {len(ref)} rows passed the checks; not posting"); failed += 1; continue
        rows = [{k: r.get(k) for k in ("key", "name", "unit", "cat", "lo", "hi", "w_lo", "w_hi", "m_lo", "m_hi", "y_lo", "y_hi")} for r in res["rows"]]
        if dry: print("   dry run: would post", len(rows), "rows"); json.dump({"day": day, "url": url, "rows": rows}, open(f"bazar-{day}.json", "w"), ensure_ascii=False); continue
        st, out = api("/api/bazar-ingest", {"day": day, "url": url, "rows": rows, "source": "github-action-ocr"})
        print("   ingest:", st, out)
        if st not in (200, 409): failed += 1
    if failed: sys.exit(1)

if __name__ == "__main__": main()

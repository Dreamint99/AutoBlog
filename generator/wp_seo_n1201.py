"""Nightly 2026-12-01: Rank Math title/description test on probashiinfo page #4044 (/flight-tracker/).
  python wp_seo_n1201.py --dump      # print current Rank Math title/description (rollback source)
  python wp_seo_n1201.py --apply     # write data/n1201.json title/description (only if live meta still matches data/n1201_backup.json)
  python wp_seo_n1201.py --rollback  # restore data/n1201_backup.json
Content, slug and post title are never changed."""
import json, os, sys
import wp_ctr as c
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "data")
mode = sys.argv[1] if len(sys.argv) > 1 else "--dump"
spec = json.load(open(os.path.join(D, "n1201.json"), encoding="utf-8"))
c.ensure_snippet()
bk = json.load(open(os.path.join(D, "n1201_backup.json"), encoding="utf-8")) if mode in ("--apply", "--rollback") else []
for p in spec:
    r = c.wp("GET", f"wp/v2/pages/{p['id']}", params={"context": "edit"})
    if not r.ok: print("GET fail", r.status_code, r.text[:200]); sys.exit(1)
    pg = r.json(); m = pg.get("meta") or {}
    cur = {"id": pg["id"], "link": pg.get("link"), "slug": pg.get("slug"), "rank_math_title": m.get("rank_math_title", ""),
           "rank_math_description": m.get("rank_math_description", ""), "modified": pg.get("modified")}
    print("CUR", json.dumps(cur, ensure_ascii=False))
    if mode == "--dump": continue
    b = next(x for x in bk if x["id"] == pg["id"])
    if mode == "--apply":
        if (cur["rank_math_title"], cur["rank_math_description"]) != (b["rank_math_title"], b["rank_math_description"]):
            print("ABORT: live meta changed since dump"); sys.exit(1)
        meta = {"rank_math_title": p["title"], "rank_math_description": p["description"]}
    elif mode == "--rollback":
        meta = {"rank_math_title": b["rank_math_title"], "rank_math_description": b["rank_math_description"]}
    else:
        print("unknown mode"); sys.exit(1)
    w = c.wp("POST", f"wp/v2/pages/{pg['id']}", json={"meta": meta})
    print("  write", mode, pg["id"], w.status_code, json.dumps((w.json().get("meta") or {}).get("rank_math_title", "") if w.ok else w.text[:300], ensure_ascii=False))
    if not w.ok: sys.exit(1)
print("done", mode)

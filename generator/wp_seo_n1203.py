"""Nightly 2026-12-03: Romania wage fact fix (3,700 lei -> 4,325 lei from 1 July 2026, HG 146/2026) + title/meta.
  python wp_seo_n1203.py --dump      # print raw content + fields as JSON (rollback source)
  python wp_seo_n1203.py --apply     # exact string replacements from data/n1203.json (only if live sha == backup sha)
  python wp_seo_n1203.py --rollback  # restore data/n1203_backup.json
Slugs are never changed."""
import json, os, sys, hashlib
import wp_ctr as c
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "data")
mode = sys.argv[1] if len(sys.argv) > 1 else "--dump"
spec = json.load(open(os.path.join(D, "n1203.json"), encoding="utf-8"))
c.ensure_snippet()
sha = lambda s: hashlib.sha256(s.encode("utf-8")).hexdigest()
bk = json.load(open(os.path.join(D, "n1203_backup.json"), encoding="utf-8")) if mode in ("--apply", "--rollback") else []
for p in spec:
    post = c.find_post(p["url"])
    if not post: print("no post", p["url"]); sys.exit(1)
    m = post.get("meta") or {}
    raw = post["content"]["raw"]
    cur = {"url": p["url"], "id": post["id"], "post_title": post["title"]["raw"], "rank_math_title": m.get("rank_math_title", ""),
           "rank_math_description": m.get("rank_math_description", ""), "excerpt": post.get("excerpt", {}).get("raw", ""),
           "modified": post.get("modified"), "sha": sha(raw)}
    print("CUR", json.dumps(cur, ensure_ascii=False))
    if mode == "--dump":
        cur["content"] = raw
        print("=====JSON BEGIN=====\n" + json.dumps(cur, ensure_ascii=False) + "\n=====JSON END=====")
        continue
    b = next(x for x in bk if x["id"] == post["id"])
    if mode == "--apply":
        if cur["sha"] != b["sha"]:
            print("ABORT: live content changed since dump", cur["sha"], b["sha"]); sys.exit(1)
        new = raw
        for old, rep in p.get("replace", []):
            n = new.count(old)
            if n < 1: print("ABORT: string not found", old[:80]); sys.exit(1)
            new = new.replace(old, rep)
            print("  replaced", n, "x", old[:60])
        body = {"content": new}
        if p.get("h1"): body["title"] = p["h1"]
        meta = {}
        if p.get("title"): meta["rank_math_title"] = p["title"]
        if p.get("description"): meta["rank_math_description"] = p["description"]
        if meta: body["meta"] = meta
    elif mode == "--rollback":
        body = {"content": b["content"], "title": b["post_title"], "excerpt": b["excerpt"],
                "meta": {"rank_math_title": b["rank_math_title"], "rank_math_description": b["rank_math_description"]}}
    else:
        print("unknown mode"); sys.exit(1)
    r = c.wp("POST", f"wp/v2/posts/{post['id']}", json=body)
    print("  write", mode, post["id"], r.status_code)
    if not r.ok: print(r.text[:300]); sys.exit(1)
    if mode == "--apply":
        chk = c.find_post(p["url"]); print("  after", chk.get("modified"), "sha", sha(chk["content"]["raw"]), "title", chk["title"]["raw"], "rm", (chk.get("meta") or {}).get("rank_math_title"))
print("done", mode)

"""Nightly 2026-11-29: factual refresh of probashiinfo posts (title/H1/Rank Math meta/excerpt + content).
  python wp_seo_n1129.py --dump      # print raw content + title + Rank Math meta + excerpt (rollback source)
  python wp_seo_n1129.py --apply     # write data/n1129/<id>.html + fields from data/n1129.json (only if live content still matches backup sha)
  python wp_seo_n1129.py --rollback  # restore data/n1129_backup.json
Slugs are never changed."""
import json, os, sys, hashlib
import wp_ctr as c
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "data")
mode = sys.argv[1] if len(sys.argv) > 1 else "--dump"
spec = json.load(open(os.path.join(D, "n1129.json"), encoding="utf-8"))
c.ensure_snippet()
sha = lambda s: hashlib.sha256(s.encode("utf-8")).hexdigest()
bk = json.load(open(os.path.join(D, "n1129_backup.json"), encoding="utf-8")) if mode in ("--apply", "--rollback") else []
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
    if mode in ("--alt", "--altrollback"):
        fm = post.get("featured_media"); med = c.wp("GET", f"wp/v2/media/{fm}", params={"context": "edit"})
        print("OLD_ALT", fm, med.json().get("alt_text", "") if med.ok else med.status_code)
        new = p["image_alt"] if mode == "--alt" else p["image_alt_old"]
        rm = c.wp("POST", f"wp/v2/media/{fm}", json={"alt_text": new}); print("  alt write", fm, rm.status_code)
        continue
    b = next(x for x in bk if x["id"] == post["id"])
    if mode == "--apply":
        if cur["sha"] != b["sha"]:
            print("ABORT: live content changed since dump", cur["sha"], b["sha"]); sys.exit(1)
        content = open(os.path.join(D, "n1129", f"{post['id']}.html"), encoding="utf-8").read()
        body = {"content": content, "title": p["h1"], "excerpt": p["excerpt"],
                "meta": {"rank_math_title": p["title"], "rank_math_description": p["description"]}}
    elif mode == "--rollback":
        body = {"content": b["content"], "title": b["post_title"], "excerpt": b["excerpt"],
                "meta": {"rank_math_title": b["rank_math_title"], "rank_math_description": b["rank_math_description"]}}
    else:
        print("unknown mode"); sys.exit(1)
    r = c.wp("POST", f"wp/v2/posts/{post['id']}", json=body)
    print("  write", mode, post["id"], r.status_code)
    if not r.ok: print(r.text[:300]); sys.exit(1)
print("done", mode)

import os, sys, json, hashlib, secrets
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base64, types, time, requests
BASE=os.environ['PROBASHIINFO_WP_URL'].rstrip('/')
H={'Authorization':'Basic '+base64.b64encode((os.environ['PROBASHIINFO_WP_USER']+':'+os.environ['PROBASHIINFO_WP_APP_PASSWORD']).encode()).decode(),'User-Agent':'AutoBlog/1.0'}
def request(method,path,**kw):
    return requests.request(method,f'{BASE}/wp-json/{path}',headers=H,timeout=60,**kw)
w=types.SimpleNamespace(wp=request)

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "n1231_probashi.json")
if os.environ.get("N1231_ACTION") == "rollback":
    path = path.replace("n1231_probashi.json", "n1231_probashi_rollback.json")
cfg = json.load(open(path, encoding="utf-8"))
apply = os.environ.get("N1231_ACTION") == cfg.get("action") and cfg.get("action") in ("apply", "rollback")
backup = []
failures = 0

def sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()

posts = []
for o in cfg["pages"]:
    r = w.wp("GET", "wp/v2/posts/%d" % o["id"], params={"context": "edit"})
    r.raise_for_status()
    p = r.json()
    b = {"id": p["id"], "slug": p["slug"], "status": p["status"], "modified": p["modified"],
         "title": p["title"]["raw"], "content": p["content"]["raw"], "excerpt": p.get("excerpt", {}).get("raw", ""),
         "meta": {k: (p.get("meta") or {}).get(k) for k in ("rank_math_title", "rank_math_description", "rank_math_focus_keyword")}}
    if p["status"] != "publish":
        sys.exit("Refusing to export non-public post %s" % p["id"])
    backup.append(b)
    posts.append((o, b))
json.dump(backup, open("/tmp/n1231_backup.json", "w", encoding="utf-8"), ensure_ascii=False)
for o, b in posts:
    print("STATE", b["id"], b["status"], b["modified"], sha(b["content"]), "slug", b["slug"])

if not apply:
    print("Dump only; no writes.")
    sys.exit(0)

# Validate every page before writing any page.
for o, b in posts:
    if b["status"] != "publish" or b["slug"] != o["slug"]:
        sys.exit("Unexpected post state %s" % b["id"])
    if sha(b["content"]) not in o["expected_sha256"]:
        sys.exit("Content changed since backup %s" % b["id"])

def live(u):
    import requests
    try:
        requests.get(u, timeout=20)
    except Exception:
        pass

for o, b in posts:
    body = {"title": o["title"], "content": o["content"], "excerpt": o["excerpt"]}
    meta = {k: v for k, v in o.get("meta", {}).items() if v is not None}
    if meta:
        body["meta"] = meta
    if cfg["action"] == "rollback" and o.get("date"):
        pass
    r = w.wp("POST", "wp/v2/posts/%d" % b["id"], json=body)
    print("WRITE", b["id"], r.status_code)
    if not r.ok:
        failures += 1
        break
    check = w.wp("GET", "wp/v2/posts/%d" % b["id"], params={"context": "edit"}).json()
    ok = check["slug"] == b["slug"] and check["content"]["raw"] == o["content"] and all((check.get("meta") or {}).get(k) == v for k, v in meta.items())
    print("CHECK", b["id"], ok)
    if not ok:
        failures += 1
        break

if failures:
    print("Failure: restoring all pre-run content.")
    for o, b in posts:
        body = {"title": b["title"], "content": b["content"], "excerpt": b["excerpt"],
                "meta": {k: v for k, v in b["meta"].items() if v is not None}}
        r = w.wp("POST", "wp/v2/posts/%d" % b["id"], json=body)
        print("RESTORE", b["id"], r.status_code)
    sys.exit(1)

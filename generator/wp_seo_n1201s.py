"""Nightly 2026-12-01: /flight-tracker/ <title>/description live in a Code Snippets snippet (page #4044 has no Rank Math meta).
  --sdump      find snippets containing the old title, print id/name/active/sha + full code (rollback source)
  --sapply     replace old title/description strings with new ones (only if code sha matches data/n1201s_backup.json)
  --srollback  reverse the two string replacements (new -> old); each string occurs once"""
import json, os, sys, hashlib
import wp_ctr as c
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data")
mode = sys.argv[1]
spec = json.load(open(os.path.join(D, "n1201s.json"), encoding="utf-8"))
sha = lambda s: hashlib.sha256(s.encode("utf-8")).hexdigest()
api = "code-snippets/v1/snippets"
snips = c.wp("GET", api).json()
hits = [s for s in snips if spec["old_title"] in (s.get("code") or "") or spec["old_desc"] in (s.get("code") or "")]
for s in hits:
    code = s["code"]
    print("SNIP", s["id"], s.get("name"), s.get("active"), s.get("scope"), sha(code), "title_n", code.count(spec["old_title"]), "desc_n", code.count(spec["old_desc"]))
if mode == "--sdump":
    for s in hits:
        print("=====JSON BEGIN=====\n" + json.dumps({"id": s["id"], "name": s.get("name"), "sha": sha(s["code"]), "code": s["code"]}, ensure_ascii=False) + "\n=====JSON END=====")
    sys.exit(0)
bk = json.load(open(os.path.join(D, "n1201s_backup.json"), encoding="utf-8"))
for b in bk:
    s = next((x for x in snips if x["id"] == b["id"]), None)
    if not s: print("missing", b["id"]); sys.exit(1)
    if mode == "--sapply":
        if sha(s["code"]) != b["sha"]: print("ABORT sha changed"); sys.exit(1)
        new = s["code"].replace(spec["old_title"], spec["new_title"]).replace(spec["old_desc"], spec["new_desc"])
    elif mode == "--srollback":
        new = s["code"].replace(spec["new_title"], spec["old_title"]).replace(spec["new_desc"], spec["old_desc"])
    else: sys.exit(1)
    r = c.wp("POST", f"{api}/{b['id']}", json={"code": new})
    if new.count(spec["new_title"] if mode=="--sapply" else spec["old_title"]) != 1: print("ABORT count"); sys.exit(1)
    print("  write", mode, b["id"], r.status_code, (r.json().get("active"), r.json().get("code_error")) if r.ok else r.text[:300])
    if not r.ok: sys.exit(1)
print("done", mode)

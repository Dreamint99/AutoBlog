"""Weekly audit 2026-11-28: fact rewrite of the passport renewal fee post (wrong Indian 'Tatkal'/36-60 page data).
  python wp_seo_w1128.py --dump      # print raw content + title + Rank Math meta (rollback source)
  python wp_seo_w1128.py --apply     # write data/w1128_content.html + title + Rank Math title/description
  python wp_seo_w1128.py --rollback  # restore from data/w1128_backup.json
Slug is never changed."""
import json, os, sys
import wp_ctr as c
HERE = os.path.dirname(os.path.abspath(__file__))
URL = "https://probashiinfo.com/paaspeaartt-nbaayn-phi-2026-6000-8500-ttaakaa-ttaattkaal-2000-ttaakaa/"
MARK = "<!-- pbd-seo-w1128 -->"
mode = sys.argv[1] if len(sys.argv) > 1 else "--dump"
c.ensure_snippet()
if mode == "--unwrap":
    # broken internal links (404 targets) -> keep anchor text, drop the <a>
    import re
    FIX = [("https://probashiinfo.com/singgaapur-oyaark-bhisaa-khrc-2026-1-40-1-60-laakh-ttaakaa-laagbe/", "/singapore-housing-guide"),
           ("https://probashiinfo.com/remittance-channels-2026-safe-ways-fees-bonus/", "/remittance-tax-guide-bangladesh")]
    for u, href in FIX:
        pst = c.find_post(u)
        if not pst: print("no post", u); continue
        r0 = pst["content"]["raw"]
        r1, n = re.subn(r'<a [^>]*href="' + re.escape(href) + r'"[^>]*>(.*?)</a>', r"\1", r0, flags=re.S)
        print("#", pst["id"], u, "links", n, "len", len(r0), "->", len(r1))
        if n:
            w = c.wp("POST", f"wp/v2/posts/{pst['id']}", json={"content": r1})
            print("  write", w.status_code)
    sys.exit(0)
post = c.find_post(URL)
if not post: print("no post", URL); sys.exit(1)
m = post.get("meta") or {}
raw = post["content"]["raw"]
print("#", post["id"], post["slug"], "len", len(raw), "modified", post.get("modified"))
print("TITLE", post["title"]["raw"]); print("RM_TITLE", m.get("rank_math_title", "")); print("RM_DESC", m.get("rank_math_description", ""))
if mode == "--dump":
    print("=====RAW BEGIN=====\n" + raw + "\n=====RAW END====="); sys.exit(0)
if mode == "--apply":
    if MARK in raw: print("= already applied"); sys.exit(0)
    spec = json.load(open(os.path.join(HERE, "data", "w1128.json"), encoding="utf-8"))
    content = open(os.path.join(HERE, "data", "w1128_content.html"), encoding="utf-8").read()
    body = {"content": MARK + "\n" + content, "title": spec["h1"],
            "meta": {"rank_math_title": spec["title"], "rank_math_description": spec["description"]}}
elif mode == "--rollback":
    b = json.load(open(os.path.join(HERE, "data", "w1128_backup.json"), encoding="utf-8"))
    body = {"content": b["content"], "title": b["post_title"],
            "meta": {"rank_math_title": b["rank_math_title"], "rank_math_description": b["rank_math_description"]}}
elif mode == "--fix2":
    # second pass: inline FAQPage JSON-LD (same pattern as wp_faq_boost), excerpt (og/twitter description), featured image alt
    spec = json.load(open(os.path.join(HERE, "data", "w1128.json"), encoding="utf-8"))
    faq = open(os.path.join(HERE, "data", "w1128_faq.json"), encoding="utf-8").read().strip()
    print("OLD_EXCERPT", post.get("excerpt", {}).get("raw", ""))
    body = {"excerpt": spec["excerpt"]}
    if '"FAQPage"' not in raw:
        body["content"] = raw.rstrip() + '\n<script type="application/ld+json">' + faq + '</script>\n'
    fm = post.get("featured_media")
    if fm:
        med = c.wp("GET", f"wp/v2/media/{fm}", params={"context": "edit"})
        if med.ok:
            print("OLD_ALT", fm, med.json().get("alt_text", ""))
            rm = c.wp("POST", f"wp/v2/media/{fm}", json={"alt_text": spec["image_alt"]})
            print("alt write", rm.status_code)
else:
    print("unknown mode"); sys.exit(1)
r = c.wp("POST", f"wp/v2/posts/{post['id']}", json=body)
print("write", mode, r.status_code)
if not r.ok: print(r.text[:300]); sys.exit(1)
print("done", mode)

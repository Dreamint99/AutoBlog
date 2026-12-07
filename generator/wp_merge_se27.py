"""SE-27 (7 Dec 2026, owner-approved): merge two probashiinfo duplicate pairs.

  python wp_merge_se27.py            # backup + dry run (prints the plan, writes nothing)
  python wp_merge_se27.py --apply    # backup, add the merged section to each keeper, 301 + draft the duplicate

Keepers (more Search Console clicks AND impressions, 7 Nov–6 Dec 2026):
  mauritius-work-permit-visa-cost-2026  (4,430 impr / 103 clicks)  ←  mauritius-work-permit-2026 (1,847 / 27)
  reaamaaniyaa-oyaark-bhisaa-2026-betn-khrc-o-shj-gaaidd (4,033 / 77)  ←  রোমানিয়া-যেতে-কত-টাকা-লা (2,491 / 39)
The duplicates' unverifiable figures (e.g. "minimum wage MUR 10,000", "average US$2,200") are NOT carried over;
only facts checked against official sources are added. Backups: output/se27_backup/ (uploaded as an artifact).
"""
import json, os, re, sys
from urllib.parse import quote
import requests
import wp_merge as wm

APPLY = "--apply" in sys.argv
B, H = wm.BASE, wm.H
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output", "se27_backup")
MARK = "<!-- se27-merge -->"
RATE_NOTE = "বিনিময় হার: ৭ ডিসেম্বর ২০২৬, open.er-api.com (১ মরিশাস রুপি ≈ ২.৬৭ টাকা; ১ লেই ≈ ২৫.২৬ টাকা)"

MAU = MARK + """
<h2>মরিশাস ওয়ার্ক পারমিট ভিসায় বেতন কত? (২০২৬, সরকারি তথ্য)</h2>
<p><strong>সংক্ষেপে:</strong> মরিশাসে ২০২৬ সালের জাতীয় সর্বনিম্ন বেতন <strong>মাসে ১৭,৭৪৫ রুপি</strong> (১ জানুয়ারি ২০২৬ থেকে কার্যকর), যা প্রায় <strong>৪৭,৪০০ টাকা</strong>। আগের বছর এটি ছিল ১৭,১১০ রুপি — অর্থাৎ বেড়েছে ৬৩৫ রুপি।</p>
<ul>
<li>সূত্র: National Minimum Wage (Amendment) Regulations 2026, Government Notice No. 8 of 2026 (Government Gazette, ১৭ জানুয়ারি ২০২৬) — <a href="https://labour.govmu.org/Documents/Legislations/NWCC/The%20National%20Minimum%20Wage_Amd_Regulations%202026%20gazetted%20on%2017.1.2026.pdf" rel="nofollow noopener" target="_blank">মরিশাস শ্রম মন্ত্রণালয়</a>।</li>
<li>এক্সপোর্ট এন্টারপ্রাইজের (কারখানা) কর্মীর ক্ষেত্রে এই অঙ্কের মধ্যে বাসস্থান ও খাবার ভাতা ধরা থাকতে পারে, তবে দুটো মিলে মাসে ৩,০০০ রুপির বেশি নয়।</li>
<li>ওভারটাইম, শিফট ভাতা বা দক্ষতাভিত্তিক বেশি বেতন নিয়োগকর্তা ও চুক্তির ওপর নির্ভর করে — চুক্তিপত্রে লেখা বেতনটাই আসল হিসাব।</li>
</ul>
<p><strong>"মাসে ২ লাখ টাকা বেতন" কি সত্যি?</strong> সরকারি কোনো সূত্রে বাংলাদেশি কর্মীদের গড় বেতন মাসে ২ লাখ টাকা — এমন তথ্য নেই। সাধারণ শ্রমিক পদে বেতন সাধারণত সর্বনিম্ন বেতন (প্রায় ৪৭,৪০০ টাকা) থেকে শুরু হয়; কেউ এর অনেক বেশি বেতনের প্রতিশ্রুতি দিলে লিখিত চুক্তি ও নিয়োগকর্তার তথ্য যাচাই করুন।</p>
<p><small>""" + RATE_NOTE + """। টাকার অঙ্ক আনুমানিক; হার প্রতিদিন বদলায়।</small></p>
"""

ROM = MARK + """
<h2>রোমানিয়ায় বেতন টাকায় কত? (২০২৬, সরকারি তথ্য)</h2>
<p>১ জুলাই ২০২৬ থেকে রোমানিয়ার সর্বনিম্ন মূল বেতন <strong>মাসে ৪,৩২৫ লেই গ্রস</strong> (প্রায় <strong>১,০৯,০০০ টাকা</strong>), কর ও কন্ট্রিবিউশন কাটার পর হাতে পান প্রায় <strong>২,৬৯৯ লেই</strong> (প্রায় <strong>৬৮,০০০ টাকা</strong>)। ১ জানুয়ারি–৩০ জুন ২০২৬ পর্যন্ত এটি ছিল ৪,০৫০ লেই।</p>
<p><small>সূত্র: Hotărârea Guvernului nr. 146/2026 ও <a href="https://mmuncii.gov.ro/salariul-de-baza-minim-brut-pe-tara-garantat-in-plata-se-majoreaza/" rel="nofollow noopener" target="_blank">রোমানিয়ার শ্রম মন্ত্রণালয় (১২ মার্চ ২০২৬)</a>। """ + RATE_NOTE + """।</small></p>
<h2>মধ্যপ্রাচ্য (কাতার, সৌদি, দুবাই, ওমান) থেকে রোমানিয়া যাওয়ার নিয়ম</h2>
<ul>
<li>প্রথমে রোমানিয়ার নিয়োগকর্তা রোমানিয়ার অভিবাসন দপ্তর (IGI) থেকে আপনার নামে <strong>work permit (aviz de muncă)</strong> নেন — এটি ছাড়া কাজের ভিসা হয় না।</li>
<li>এরপর লং-স্টে কাজের ভিসার (D/AM) আবেদন করা যায় যে দেশে আপনি বৈধভাবে থাকেন সেখানকার রোমানিয়ান দূতাবাস/কনস্যুলেটে — তাই বৈধ রেসিডেন্সি (ইকামা/রেসিডেন্স ভিসা) থাকলে উপসাগরীয় দেশ থেকেই আবেদন করা যায়।</li>
<li>বাংলাদেশ থেকে যাওয়ার তুলনায় বিমান ভাড়া কম হতে পারে, তবে পারমিট ও ভিসার ধাপ একই। কোনো এজেন্সি "পারমিট ছাড়াই ভিসা" বললে সেটি এড়িয়ে চলুন।</li>
</ul>
"""

PLAN = [
    ("mauritius-work-permit-visa-cost-2026", "mauritius-work-permit-2026", MAU),
    ("reaamaaniyaa-oyaark-bhisaa-2026-betn-khrc-o-shj-gaaidd", quote("রোমানিয়া-যেতে-কত-টাকা-লা").lower(), ROM),
]


def full(slug):
    r = requests.get(f"{B}/wp-json/wp/v2/posts", headers=H, timeout=60,
                     params={"slug": slug, "status": "publish,draft", "context": "edit"})
    r.raise_for_status()
    rows = r.json()
    return rows[0] if rows else None


def insert(raw: str, block: str) -> str:
    """Before the FAQ block if there is one, else at the end."""
    m = re.search(r"<h2[^>]*>\s*(?:Frequently asked questions|সাধারণ প্রশ্ন|প্রবাসীদের সাধারণ প্রশ্ন)", raw)
    return raw[:m.start()] + block + "\n" + raw[m.start():] if m else raw + "\n" + block


def main():
    os.makedirs(OUT, exist_ok=True)
    api = f"{B}/wp-json/code-snippets/v1/snippets"
    snip = next((s for s in requests.get(api, headers=H, timeout=60).json() if s.get("name") == wm.SNIPPET_NAME), None)
    json.dump(snip, open(os.path.join(OUT, "snippet-before.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    redirects = dict(re.findall(r"'([^']+)' => '([^']+)'", (snip or {}).get("code") or ""))
    print(f"redirect snippet: {'id ' + str(snip['id']) if snip else 'none'}, {len(redirects)} existing redirects")
    todo = []
    for keep_slug, dup_slug, block in PLAN:
        keep, dup = full(keep_slug), full(dup_slug)
        for p in (keep, dup):
            if p:
                json.dump(p, open(os.path.join(OUT, f"post-{p['id']}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        if not keep or keep["status"] != "publish":
            print("SKIP: keeper not published:", keep_slug); continue
        print(f"KEEP {keep['id']} /{keep['slug']}  ({len(keep['content']['raw'])} chars)")
        print(f"  301 {dup['id'] if dup else '?'} /{dup_slug} ({dup['status'] if dup else 'missing'}) → /{keep['slug']}")
        has = MARK in keep["content"]["raw"]
        print("  merged section:", "already present" if has else "will be inserted")
        todo.append((keep, dup, dup_slug, block, has))
    if not APPLY:
        print("dry run — nothing written"); return
    for keep, dup, dup_slug, block, has in todo:
        if not has:
            r = requests.post(f"{B}/wp-json/wp/v2/posts/{keep['id']}", headers=H, timeout=60,
                              json={"content": insert(keep["content"]["raw"], block)})
            print("update keeper", keep["id"], r.status_code); r.raise_for_status()
        redirects[dup_slug.lower()] = keep["slug"]
    body = {"name": wm.SNIPPET_NAME, "code": wm.snippet_code(redirects), "scope": "front-end", "active": True}
    r = requests.post(f"{api}/{snip['id']}" if snip else api, headers=H, json=body, timeout=60)
    print("snippet", r.status_code); r.raise_for_status()
    if snip is None:
        requests.post(f"{api}/{r.json().get('id')}/activate", headers=H, timeout=60)
    for keep, dup, *_ in todo:
        if dup and dup["status"] == "publish":
            r = requests.post(f"{B}/wp-json/wp/v2/posts/{dup['id']}", headers=H, json={"status": "draft"}, timeout=60)
            print("draft duplicate", dup["id"], r.status_code)
    print("done")


if __name__ == "__main__":
    main()

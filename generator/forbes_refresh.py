"""Daily Forbes real-time refresh for Countly's "richest people" pages (added 7 Dec 2026).

    python forbes_refresh.py            # fetch Forbes, rewrite the live boxes in D1
    python forbes_refresh.py --dry-run  # fetch + render + print, no D1 write

What it touches (site countly, status published, slugs unchanged):
  * the world page  richest-people-in-the-world-2026-net-worth-rankings-trends  (whole body is generated)
  * every country page  top-N-richest-people-in-<country>-2026 / richest-people-in-<country>-2026-…
    → the quick answer + the <!-- live-forbes --> box at the top, meta description, excerpt, FAQ/JSON-LD answers
  * the #live-update-world callout at the top of the overlapping world-level pages

FAIL-SAFE: if the Forbes fetch fails or the data looks wrong (too few people, #1 under $100B, data older
than 48 h) it logs "SKIP" and exits 0 WITHOUT writing anything. A country with no Forbes billionaire is
left untouched. Nothing is estimated: every figure is copied from Forbes' rank/finalWorth/source fields.
"""
import html, json, os, re, subprocess, sys, tempfile, urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
DRY = "--dry-run" in sys.argv
ROOT = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(ROOT, "..", "web")
SITE = "countly"
WORLD_SLUG = "richest-people-in-the-world-2026-net-worth-rankings-trends"
FORBES = ("https://www.forbes.com/forbesapi/person/rtb/0/position/true.json?fields=rank,personName,finalWorth,"
          "countryOfCitizenship,source,industries,gender,timestamp&limit=5000")
E = html.escape
COUNTRY_RE = re.compile(r"^(?:top-\d+-richest-people-in-(.+?)-2026|richest-people-in-(.+?)-2026-(?:billionaires-net-worth|top-10-billionaires-net-worth))$")
SKIP_COUNTRIES = {"Bangladesh", "Dubai", "The World"}  # no Forbes citizenship to map to
DUPES_TOP5 = ["richest-man-in-the-world-2026-musk-839b-forbes-1t-bloomberg", "richest-billionaires-in-the-world-2026-top-10-net-worths",
              "richest-billionaires-2026-top-10-net-worth-ai-shift", "richest-billionaires-2026-updated-top-20-net-worth-ranking",
              "richest-billionaires-2026-net-worth-ranking-biggest-gains", "forbes-billionaires-list-2026-top-10-richest-ranked",
              "richest-tech-founders-2026-elon-musk-1-1t-net-worth", "richest-tech-billionaires-2026-10-surprising-shifts"]
DUPE_BYCOUNTRY = "billionaire-wealth-by-country-2026-16t-richest-hold"
DUPE_WOMEN = "richest-women-in-the-world-2026-complete-list-net-worth"


def log(m):
    print(f"{datetime.now():%Y-%m-%d %H:%M:%S} {m}", flush=True)


def b(v):
    return f"${v/1000:,.1f}B"


# ---------- D1 via wrangler (same path as modules/store.py) ----------
def _wrangler(args):
    env = dict(os.environ)
    for npx in ("npx.cmd", "npx"):
        try:
            return subprocess.run([npx, "wrangler", "d1", "execute", "autoblog-content", "--remote", *args], cwd=WEB,
                                  capture_output=True, text=True, timeout=300, encoding="utf-8", errors="replace", env=env)
        except FileNotFoundError:
            continue
    raise RuntimeError("wrangler not found")


def d1_read(sql):
    r = _wrangler(["--command", sql, "--json"])
    data = json.loads(r.stdout)
    return data[0]["results"]


def q(v):
    return "NULL" if v is None else "'" + str(v).replace("'", "''") + "'"


def d1_write(stmts):
    with tempfile.NamedTemporaryFile("w", suffix=".sql", delete=False, encoding="utf-8") as f:
        f.write("\n".join(stmts))
        path = f.name
    try:
        r = _wrangler(["--file", path, "--yes"])
        out = (r.stdout or "") + (r.stderr or "")
        if r.returncode != 0 or "Executed" not in out:
            raise RuntimeError(f"D1 write failed rc={r.returncode}: {out[-300:]}")
    finally:
        os.unlink(path)


# ---------- Forbes ----------
def fetch_forbes():
    req = urllib.request.Request(FORBES, headers={"User-Agent": "Mozilla/5.0 (Countly data refresh)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.loads(r.read())
    people = [p for p in data["personList"]["personsLists"] if p.get("finalWorth", 0) >= 1000 and p.get("countryOfCitizenship") and p.get("personName")]
    people.sort(key=lambda p: -p["finalWorth"])
    return people


def validate(people):
    if len(people) < 2000:
        return f"only {len(people)} billionaires in the feed"
    if people[0]["finalWorth"] < 100_000:
        return f"#1 worth {people[0]['finalWorth']} M looks wrong"
    ts = max(p.get("timestamp") or 0 for p in people[:50])
    age_h = (datetime.now(timezone.utc).timestamp() * 1000 - ts) / 3.6e6 if ts else 1e9
    if age_h > 48:
        return f"Forbes data is {age_h:.0f} h old"
    return None


def asof_of(people):
    ts = max(p.get("timestamp") or 0 for p in people[:50]) / 1000
    d = datetime.fromtimestamp(ts, timezone.utc)
    return f"{d.day} {d:%B %Y}", d


# ---------- renderers ----------
def world_body(d, A):
    women = [p for p in d[:100] if p.get("gender") == "F"]
    m, bz = d[0], d[1]
    t10 = sum(p["finalWorth"] for p in d[:10]) / 1e6
    tech10 = sum(1 for p in d[:10] if (p.get("industries") or [""])[0] == "Technology")
    us10 = sum(1 for p in d[:10] if p["countryOfCitizenship"] == "United States")
    ind = Counter((p.get("industries") or ["Other"])[0] for p in d[:25])
    cty = Counter(p["countryOfCitizenship"] for p in d[:25])
    rows = "".join(f"<tr><td>{i+1}</td><td>{E(p['personName'])}</td><td>{b(p['finalWorth'])}</td><td>{E(p.get('source') or '')}</td><td>{E(p['countryOfCitizenship'])}</td></tr>" for i, p in enumerate(d[:25]))
    body = f"""<div class="key-takeaways"><h2>Key takeaways</h2><ul>
<li>{E(m['personName'])} is the richest person in the world with {b(m['finalWorth'])}, per the Forbes Real-Time Billionaires list on {A}.</li>
<li>{E(bz['personName'])} is second at {b(bz['finalWorth'])} — {E(m['personName'])} leads by about ${(m['finalWorth']-bz['finalWorth'])/1000:,.0f} billion.</li>
<li>The top 10 together hold about ${t10:.2f} trillion; {tech10} of the 10 made their fortunes in technology and {us10} are US citizens.</li>
""" + (f"<li>{len(women)} of the 100 richest people are women; the richest woman is {E(women[0]['personName'])} ({b(women[0]['finalWorth'])}).</li>\n" if women else "") + f"""</ul></div>
<p>This is the list of the <strong>richest people in the world</strong> as of {A}, taken directly from the <a href="https://www.forbes.com/real-time-billionaires/" rel="nofollow">Forbes Real-Time Billionaires</a> data. Net worth moves with share prices every trading day, so figures below are a snapshot, not a forecast. All values are in US dollars.</p>
<h2>Top 25 richest people in the world ({A.split(' ',1)[1]})</h2>
<div class="table-wrap"><table><thead><tr><th>Rank</th><th>Name</th><th>Net worth</th><th>Source of wealth</th><th>Citizenship</th></tr></thead><tbody>{rows}</tbody></table></div>
<p><em>Source: Forbes Real-Time Billionaires, retrieved {A}. "&amp; family" means Forbes counts the fortune as shared by a family.</em></p>
<h2>Who leads, and by how much</h2>
<p>{E(m['personName'])} ({E(m.get('source') or '')}) is first with {b(m['finalWorth'])}, {m['finalWorth']/bz['finalWorth']:.1f}× the fortune of the number two, {E(bz['personName'])} ({E(bz.get('source') or '')}, {b(bz['finalWorth'])}). Third is {E(d[2]['personName'])} ({b(d[2]['finalWorth'])}), fourth {E(d[3]['personName'])} ({b(d[3]['finalWorth'])}) and fifth {E(d[4]['personName'])} ({b(d[4]['finalWorth'])}).</p>
<h2>By industry and country (top 25)</h2>
<ul>{''.join(f'<li>{E(k)}: {v} people</li>' for k, v in ind.most_common())}</ul>
<ul>{''.join(f'<li>{E(k)}: {v}</li>' for k, v in cty.most_common())}</ul>
""" + (f"<h2>Richest women in the world (top 5)</h2>\n<ol>{''.join(f'<li>{E(p['personName'])} — {b(p['finalWorth'])} ({E(p.get('source') or '')}, {E(p['countryOfCitizenship'])})</li>' for p in women[:5])}</ol>\n" if women else "") + f"""<h2>Related rankings on Countly</h2>
<ul><li><a href="/top-100-richest-people-in-united-states-2026">Top 100 richest people in the United States</a></li>
<li><a href="/richest-people-asia-2026-net-worth-rankings-top-10-per-country">Richest people in Asia</a></li>
<li><a href="/top-11-richest-people-in-saudi-arabia-2026">Richest people in Saudi Arabia</a></li>
<li><a href="/richest-families-2026-ultimate-top-10-dynasties-ranked">Richest families in the world</a></li></ul>
<h3>How this list is made</h3>
<p>Countly copies the rank, net worth, source and citizenship fields from Forbes' real-time list on the date shown and does not estimate any figure itself. Forbes values public stakes at market prices and private assets from its own estimates; Bloomberg's Billionaires Index uses a different method, so its numbers can differ. This page is refreshed daily.</p>"""
    faq = [{"q": "Who is the richest person in the world right now?", "a": f"{m['personName']}, with a net worth of {b(m['finalWorth'])} on the Forbes Real-Time Billionaires list on {A}."},
           {"q": "Who are the top 5 richest people in the world?", "a": "; ".join(f"{i+1}. {p['personName']} ({b(p['finalWorth'])})" for i, p in enumerate(d[:5])) + f" — Forbes real-time data, {A}."},
           {"q": "How much do the 10 richest people own together?", "a": f"About ${t10:.2f} trillion combined on {A} (Forbes real-time)."}]
    if women:
        faq.insert(2, {"q": "Who is the richest woman in the world?", "a": f"{women[0]['personName']} ({women[0].get('source')}), worth {b(women[0]['finalWorth'])} on {A}, per Forbes."})
    body += "<section class='faq'><h2>Frequently asked questions</h2>" + "".join(f"<div class='faq-item'><h3>{E(f['q'])}</h3><p>{E(f['a'])}</p></div>" for f in faq) + "</section>"
    md = f"{m['personName']} leads at {b(m['finalWorth'])}, then {bz['personName']} and {d[2]['personName']}. Top 25 richest people in the world, Forbes real-time data, {A}."
    return body, md, faq


THE = {"United States", "United Kingdom", "United Arab Emirates", "Netherlands", "Philippines", "Czech Republic", "Czechia"}


def the(c):
    return f"the {c}" if c in THE else c


def country_box(c, L, d, A):
    p1, n = L[0], len(L)
    cc = c
    c = the(c)
    rank = {id(p): i + 1 for i, p in enumerate(d)}
    tr = "".join(f"<tr><td>{i+1}</td><td>{E(p['personName'])}</td><td>{b(p['finalWorth'])}</td><td>{E(p.get('source') or '')}</td><td>#{rank[id(p)]}</td></tr>" for i, p in enumerate(L[:10]))
    tot = sum(p["finalWorth"] for p in L) / 1000
    qa = (f'<p class="quick-answer"><strong>Quick answer:</strong> As of {A}, {E(p1["personName"])} is the richest person in {E(c)} with {b(p1["finalWorth"])} (Forbes real-time). '
          + ((f'Next are {E(L[1]["personName"])} ({b(L[1]["finalWorth"])})' + (f' and {E(L[2]["personName"])} ({b(L[2]["finalWorth"])})' if n > 2 else '') + '.') if n > 1 else '') + '</p>')
    box = (f'<div class="cn-note" role="note" id="live-update"><b>Updated {A} — latest Forbes real-time figures</b>'
           f'<p>{E(c[0].upper() + c[1:])} has <strong>{n} billionaire{"s" if n != 1 else ""}</strong> on the Forbes Real-Time Billionaires list today, worth about <strong>${tot:,.1f} billion</strong> combined. '
           f'The richest is <strong>{E(p1["personName"])}</strong> ({E(p1.get("source") or "")}) with <strong>{b(p1["finalWorth"])}</strong>, #{rank[id(p1)]} in the world.</p>'
           f'<div class="table-wrap"><table class="cn-rich"><thead><tr><th>#</th><th>Name</th><th>Net worth</th><th>Source</th><th>World rank</th></tr></thead><tbody>{tr}</tbody></table></div>'
           f'<p><small>Source: <a href="https://www.forbes.com/real-time-billionaires/" rel="nofollow">Forbes Real-Time Billionaires</a>, retrieved {A}. The longer profiles further down this page were written from an earlier snapshot (mid-2026), so their figures can differ from today\'s; the table above is the current one. See also the <a href="/{WORLD_SLUG}">world top 25</a>.</small></p></div>')
    return qa, box


LIVE_RE = re.compile(r'^<!-- live-forbes -->.*?<!-- /live-forbes -->\n', re.S)
LEGACY_RE = re.compile(r'^<div class="cn-note" role="note" id="live-update">.*?</small></p></div>\n', re.S)
ABOOST_RE = re.compile(r'<!-- ab-boost -->.*?<!-- /ab-boost -->\n?', re.S)
WORLD_CALLOUT_RE = re.compile(r'^<div class="cn-note" role="note" id="live-update-world">.*?</div>\n', re.S)


def strip_country_head(body):
    body = ABOOST_RE.sub("", body, count=1).lstrip("\n")
    body = LIVE_RE.sub("", body, count=1)
    body = LEGACY_RE.sub("", body, count=1)
    return body


def fix_answers(faq_json, schema_json, c, p1, n, A, md):
    c = the(c)
    ans = f"As of {A}, {p1['personName']} is the richest person in {c}, with a net worth of {b(p1['finalWorth'])} on the Forbes Real-Time Billionaires list."
    ans2 = f"{c[0].upper() + c[1:]} has {n} billionaire{'s' if n != 1 else ''} on the Forbes Real-Time Billionaires list as of {A}."

    def pick(qn):
        ql = (qn or "").lower()
        if "richest" in ql and ("who is" in ql or "who's" in ql):
            return ans
        if "how many billionaires" in ql:
            return ans2
        return None
    try:
        faq = json.loads(faq_json) if faq_json else []
    except Exception:
        faq = []
    for f in faq:
        a = pick(f.get("q"))
        if a:
            f["a"] = a
    try:
        sch = json.loads(schema_json) if schema_json else None
    except Exception:
        sch = None
    if isinstance(sch, dict):
        for g in sch.get("@graph", []):
            if g.get("@type") == "Article":
                g["dateModified"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
                g["description"] = md
            if g.get("@type") == "FAQPage":
                for qq in g.get("mainEntity", []):
                    a = pick(qq.get("name"))
                    if a:
                        qq.setdefault("acceptedAnswer", {})["text"] = a
    return json.dumps(faq, ensure_ascii=False), (json.dumps(sch, ensure_ascii=False) if sch is not None else schema_json)


def country_name(slug):
    m = COUNTRY_RE.match(slug)
    return (m.group(1) or m.group(2)).replace("-", " ").title() if m else None


def main():
    try:
        d = fetch_forbes()
    except Exception as e:
        log(f"SKIP: Forbes fetch failed ({str(e)[:160]}) — nothing written")
        return 0
    bad = validate(d)
    if bad:
        log(f"SKIP: Forbes data rejected ({bad}) — nothing written")
        return 0
    A, _ = asof_of(d)
    by = defaultdict(list)
    for p in d:
        by[p["countryOfCitizenship"]].append(p)
    log(f"Forbes OK: {len(d)} billionaires, #1 {d[0]['personName']} {b(d[0]['finalWorth'])}, as of {A}")

    rows = d1_read("SELECT id, slug, body_html, faq, schema FROM articles WHERE site_id='countly' AND status='published' "
                   "AND instr(slug,'richest')>0")
    stmts, n_c, n_w, n_x = [], 0, 0, 0
    top5 = ", ".join(f"{i+1}. {p['personName']} ({b(p['finalWorth'])})" for i, p in enumerate(d[:5]))
    for r in rows:
        slug, body = r["slug"], r.get("body_html") or ""
        if slug == WORLD_SLUG:
            wb, md, faq = world_body(d, A)
            sch = {"@context": "https://schema.org", "@graph": [
                {"@type": "Article", "headline": "Richest People in the World 2026: Top 25 Live Forbes Ranking", "description": md,
                 "image": f"https://countly.net/card/{WORLD_SLUG}?v=3", "dateModified": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                 "author": {"@type": "Organization", "name": "Countly"}, "publisher": {"@type": "Organization", "name": "Countly"},
                 "citation": "https://www.forbes.com/real-time-billionaires/"},
                {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in faq]}]}
            wc = len(re.sub("<[^>]+>", " ", wb).split())
            stmts.append(f"UPDATE articles SET body_html={q(wb)}, meta_description={q(md)}, excerpt={q(md)}, faq={q(json.dumps(faq, ensure_ascii=False))}, "
                         f"schema={q(json.dumps(sch, ensure_ascii=False))}, word_count={wc} WHERE id={q(r['id'])} AND site_id='countly';")
            n_w += 1
            continue
        c = country_name(slug)
        if c and c not in SKIP_COUNTRIES:
            L = by.get(c)
            if not L:
                log(f"  keep {slug}: no Forbes billionaire with citizenship '{c}'")
                continue
            qa, box = country_box(c, L, d, A)
            new = f"<!-- ab-boost -->{qa}<!-- /ab-boost -->\n<!-- live-forbes -->{box}<!-- /live-forbes -->\n" + strip_country_head(body)
            md = f"Richest people in {the(c)} (Dec 2026): {L[0]['personName']} leads at {b(L[0]['finalWorth'])}. {len(L)} billionaires, live Forbes ranking updated {A}."
            md = md.replace("Dec 2026", A.split(" ", 1)[1][:3] + " " + A.split(" ")[-1])
            if len(md) > 160:
                md = md.split(". ")[0] + f". Forbes real-time ranking, {A}."
            faq, sch = fix_answers(r.get("faq"), r.get("schema"), c, L[0], len(L), A, md)
            stmts.append(f"UPDATE articles SET body_html={q(new)}, meta_description={q(md)}, excerpt={q(md)}, faq={q(faq)}, schema={q(sch)} "
                         f"WHERE id={q(r['id'])} AND site_id='countly';")
            n_c += 1
            continue
        if WORLD_CALLOUT_RE.match(body):
            if slug == DUPE_WOMEN:
                w = [p for p in d if p.get("gender") == "F"][:10]
                tr = "".join(f"<tr><td>{i+1}</td><td>{E(p['personName'])}</td><td>{b(p['finalWorth'])}</td><td>{E(p.get('source') or '')}</td><td>{E(p['countryOfCitizenship'])}</td></tr>" for i, p in enumerate(w))
                box = f'<div class="cn-note" role="note" id="live-update-world"><b>Updated {A} — richest women in the world (Forbes real-time)</b><div class="table-wrap"><table><thead><tr><th>#</th><th>Name</th><th>Net worth</th><th>Source</th><th>Citizenship</th></tr></thead><tbody>{tr}</tbody></table></div><p><small>Source: Forbes Real-Time Billionaires, retrieved {A}. Figures in the article below come from an earlier date and may differ.</small></p></div>\n'
            elif slug == DUPE_BYCOUNTRY:
                cnt = Counter(p["countryOfCitizenship"] for p in d)
                ws = defaultdict(float)
                for p in d:
                    ws[p["countryOfCitizenship"]] += p["finalWorth"]
                tr = "".join(f"<tr><td>{i+1}</td><td>{E(k)}</td><td>{v}</td><td>${ws[k]/1e6:,.2f}T</td></tr>" for i, (k, v) in enumerate(cnt.most_common(20)))
                box = f'<div class="cn-note" role="note" id="live-update-world"><b>Updated {A} — billionaires by country (Forbes real-time)</b><p>Forbes\' real-time list counts <strong>{len(d):,} billionaires</strong> worth about <strong>${sum(p["finalWorth"] for p in d)/1e6:,.1f} trillion</strong> in total.</p><div class="table-wrap"><table><thead><tr><th>#</th><th>Country (citizenship)</th><th>Billionaires</th><th>Combined net worth</th></tr></thead><tbody>{tr}</tbody></table></div><p><small>Source: Forbes Real-Time Billionaires, retrieved {A}. Figures in the article below come from an earlier date. See the <a href="/{WORLD_SLUG}">world top 25</a>.</small></p></div>\n'
            else:
                box = f'<div class="cn-note" role="note" id="live-update-world"><b>Update, {A}:</b><p>Today\'s Forbes real-time top 5: {E(top5)}. Figures in the article below come from an earlier date and may differ. Full current list: <a href="/{WORLD_SLUG}">Richest people in the world — top 25 (live Forbes data)</a>.</p></div>\n'
            stmts.append(f"UPDATE articles SET body_html={q(box + WORLD_CALLOUT_RE.sub('', body, count=1))} WHERE id={q(r['id'])} AND site_id='countly';")
            n_x += 1
    log(f"planned: world {n_w}, country {n_c}, callouts {n_x} ({len(stmts)} UPDATEs)")
    bad = [x[:90] for x in stmts if x.count('id="live-update"') > 1 or x.count("<!-- ab-boost -->") > 1 or x.count('id="live-update-world"') > 1]
    if bad:
        log(f"SKIP: {len(bad)} rendered pages would carry a duplicated box — nothing written: {bad[:3]}")
        return 0
    if DRY:
        for s in stmts[:2]:
            print(s[:400] + " …")
        log("dry-run: nothing written")
        return 0
    for i in range(0, len(stmts), 10):
        d1_write(stmts[i:i + 10])
    log(f"✅ wrote {len(stmts)} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())

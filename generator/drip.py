"""Daily drip — publish a few NEW unique articles per run, until a site hits its target.

This is the Google-safe way to scale: gradual cadence, not a one-shot mass dump.
Runs the full 3-agent SEO pipeline and writes straight to Supabase (no admin server needed),
so it can be scheduled (Windows Task Scheduler / cron).

Usage:
    python drip.py [site_id] [count_per_run] [target_total]
Examples:
    python drip.py qatarexperts 3 50      # 3 new/day until the site has 50
    python drip.py all 1 50               # 1 new/day for EVERY site until each has 50
"""
import sys
import json
import os
import time
from urllib.parse import unquote
from datetime import datetime

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from modules import store
from modules import pipeline as _pipe
from modules.pipeline import generate_article, suggest_titles
from modules.data_managed import is_data_managed

# CLI values. Parsed in _parse_cli() under __main__ only, so other scripts
# (hot_drip.py imports datapage_avoid / ranked_guard) can import this module
# without their own argv being read as "site count target".
SITE = "qatarexperts"
PER_RUN = 3
TARGET = 50
# Optional 4th arg: a seed/theme so this run's titles stay in one category
# (e.g. "richest billionaires net worth" for Countly's daily wealth article).
SEED = ""
# Optional batch knobs (used by the manual-batch workflow):
#   DRIP_TAG   — forced FIRST tag, which sites render as the article's category label
#   DRIP_STYLE — extra writing-style guidance appended to the site's tone
TAG = os.getenv("DRIP_TAG", "").strip()
STYLE = os.getenv("DRIP_STYLE", "").strip()
_LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output", "drip.log")


def _parse_cli(argv: list) -> None:
    global SITE, PER_RUN, TARGET, SEED
    SITE = argv[1] if len(argv) > 1 else "qatarexperts"
    PER_RUN = int(argv[2]) if len(argv) > 2 else 3
    TARGET = int(argv[3]) if len(argv) > 3 else 50
    SEED = argv[4] if len(argv) > 4 else ""


def _target_for(site_id: str) -> int:
    """DRIP_TARGET_OVERRIDES="walvi=1000,countly=1000" raises one site's cap above the CLI target
    (used by `drip.py all`, which shares one target across sites)."""
    for part in os.getenv("DRIP_TARGET_OVERRIDES", "").split(","):
        k, _, v = part.partition("=")
        if k.strip() == site_id and v.strip().isdigit():
            return int(v)
    return TARGET


# ── Dedupe-to-update (7 Dec 2026) ──
# A planned title that matches a PUBLISHED article on the same site (title / keyword / slug words)
# refreshes that article in place (same id + slug, content_update.py's path) instead of adding a
# competing URL. Off with DRIP_DEDUPE_UPDATE=0. WordPress sites (probashiinfo) keep their own guards.
DEDUPE_UPDATE = os.getenv("DRIP_DEDUPE_UPDATE", "1") != "0"
DEDUPE_THRESH = float(os.getenv("DRIP_DEDUPE_THRESH", "0.65"))
# Don't rewrite the same page again if it was (re)written less than this many days ago.
REFRESH_MIN_DAYS = int(os.getenv("DRIP_REFRESH_MIN_DAYS", "21"))


def match_existing(text: str, published: list) -> dict | None:
    """The published article `text` would cannibalise (best title / keyword / slug-word overlap), if any."""
    a_t, low = _pipe._tokens(text), (text or "").strip().lower()
    best, best_k = None, (0.0, 0)
    for a in published:
        cands = [c for c in (a.get("title", ""), a.get("keyword", ""), unquote(a.get("slug") or "").replace("-", " ")) if c]
        js = [1.0 if c.strip().lower() == low else (len(a_t & _pipe._tokens(c)) / len(a_t | _pipe._tokens(c)) if a_t and _pipe._tokens(c) else 0.0)
              for c in cands]
        # tie-break on how many of the planned words the article covers at all ("india" beats a world page)
        k = (max(js, default=0.0), len(a_t & set().union(*[_pipe._tokens(c) for c in cands])) if cands else 0)
        if k > best_k:
            best, best_k = a, k
    return best if best_k[0] >= DEDUPE_THRESH else None


def _age_days(a: dict) -> float:
    try:
        t = datetime.fromisoformat(str(a.get("created_at", "")).replace("Z", "+00:00"))
        from datetime import timezone as _tz
        return (datetime.now(_tz.utc) - (t if t.tzinfo else t.replace(tzinfo=_tz.utc))).total_seconds() / 86400
    except Exception:
        return 9999.0


def _refresh_title(a: dict) -> str:
    import re as _r
    return _r.sub(r"\b20[2-3]\d\b", str(datetime.now().year), a.get("title", ""))


def _apply_tag() -> None:
    if not TAG:
        return
    _add_article = store.add_article

    def _add_tagged(article: dict) -> dict:
        rest = [t for t in article.get("tags") or [] if t.strip().lower() != TAG.lower()]
        article["tags"] = [TAG] + rest
        return _add_article(article)

    store.add_article = _add_tagged


def log(msg: str):
    line = f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}"
    print(line)
    try:
        with open(_LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def _coverage(site_id: str):
    # DRIP_COVERAGE=<name> picks data/coverage_<name>.json (e.g. probashiinfo_visa); default: coverage_<site>.json
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", f"coverage_{os.getenv('DRIP_COVERAGE') or site_id}.json")
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return None


def coverage_seed(cov: dict, titles: list[str]) -> str:
    """Least-covered country first, then its least-covered topic, then the next idea for that cell —
    so a site like GCCGuide fills every country x topic instead of writing about one country."""
    import re as _re
    cs = {c: _re.compile(v[0], _re.I) for c, v in cov["countries"].items()}
    ts = [(t, _re.compile(t["re"], _re.I)) for t in cov["topics"]]
    if cov.get("once"):  # one guide per country, in list order; "" when every country is covered
        tr = _re.compile(cov["topics"][0]["re"], _re.I)
        todo = [c for c, r in cs.items() if not any(r.search(x) and tr.search(x) for x in titles)]
        if not todo:
            return ""
        c = todo[0]
        return (f"{cov['countries'][c][1]} — {cov['topics'][0]['ideas'][0]}. The title MUST name {c} explicitly and the whole article "
                f"must be about working in {c} only.")
    cnt = {c: sum(1 for x in titles if r.search(x)) for c, r in cs.items()}
    country = min(cnt, key=lambda c: (cnt[c], list(cs).index(c)))
    mine = [x for x in titles if cs[country].search(x)]
    tc = [(sum(1 for x in mine if r.search(x)), i, t) for i, (t, r) in enumerate(ts)]
    have, _, topic = min(tc, key=lambda z: (z[0], z[1]))
    idea = topic["ideas"][have % len(topic["ideas"])]
    label = cov["countries"][country][1]
    return (f"{label}: {idea}. The title MUST name {country} explicitly and be about {country} only "
            f"(not Qatar or another GCC country unless it is {country}).")


# Words that say how people ask, not what about: "how many people speak english" is about {english}.
_GENERIC = set("how many much people person top best popular most largest biggest world worlds number numbers list use used "
               "using play playing speak count users user there are is the in of for and to by what which who whats does do "
               "2024 2025 2026 2027 10 20 50 100 mobile online today now new latest".split()) | {
    "কত", "টাকা", "লাগে", "লাগবে", "কি", "কী", "কোন", "দেশ", "দেশের", "দেশে", "যেতে", "যাওয়ার", "উপায়", "নিয়ম", "সহজ",
    "সালে", "বর্তমানে", "আছে", "চালু", "করতে", "করার"}


_BRANDS = ("countly", "visapoint", "infkey", "gccguide", "ninetymins", "probashi", "প্রবাসী ইনফো", "colours of bangladesh")


# Bangla inflection suffixes: "ভিসায়" / "ভিসার" / "ভিসাতে" are all "ভিসা". Two words match when the
# longer one is the shorter one plus one of these (both spellings of য়: U+09DF and য+nukta).
_BN_SUFFIXES = sorted({"\u09df", "\u09af\u09bc", "\u09df\u09c7", "\u09af\u09bc\u09c7", "\u09df\u09c7\u09b0",
                       "\u09af\u09bc\u09c7\u09b0", "র", "ের", "এর", "তে", "েতে", "কে", "দের", "গুলো", "গুলোর",
                       "গুলোতে", "টি", "টা", "টির", "টার", "ে"}, key=len, reverse=True)


def _bn_base(w: str) -> str:
    """Drop ONE inflection suffix when what is left is still a word (2+ letters)."""
    for suf in _BN_SUFFIXES:
        if w.endswith(suf) and len(w) - len(suf) >= 2:
            return w[: -len(suf)]
    return w


def _wmatch(a: str, b: str) -> bool:
    if a == b:
        return True
    lo, hi = (a, b) if len(a) <= len(b) else (b, a)
    return len(lo) >= 2 and hi.startswith(lo) and hi[len(lo):] in _BN_SUFFIXES


def _fuzzy_overlap(a: set, b: set) -> int:
    """|a & b| where Bangla inflected forms count as the same word."""
    return sum(1 for x in a if any(_wmatch(x, y) for y in b))


def _topic_words(text: str) -> set:
    return {w for w in _pipe._tokens(text) if w not in _GENERIC and _bn_base(w) not in _GENERIC}


# probashiinfo: country + intent of a post (Bangla title, transliterated slug, or English). A topic is
# blocked when 2+ published posts already target the same country AND intent (e.g. 13 Saudi visa-check
# posts). Patterns are prefixes, so inflected forms (সৌদির, ভিসায়) match too.
_YA = "(?:\u09df|\u09af\u09bc)"  # য় in either encoding
_PB_COUNTRIES = {
    "saudi": r"সৌদি|saudi|soudi|souDi",
    "uae": r"দুবাই|আমিরাত|আবুধাবি|শারজা|dubai|dubaai|\buae\b|amiraat|emirates",
    "qatar": r"কাতার|qatar|kaataar|kataar",
    "kuwait": rf"কু{_YA}েত|kuwait|kuyet",
    "oman": r"ওমান|\boman|omaan",
    "bahrain": r"বাহরাইন|bahrain|baahraain",
    "malaysia": rf"মাল{_YA}েশি{_YA}া|malaysia|maalyeshiyaa|malayeshia",
    "singapore": r"সিঙ্গাপুর|singapore|singgaapur|singapur",
    "italy": r"ইতালি|italy|itaali",
    "romania": rf"রোমানি{_YA}া|romania|romaaniyaa",
    "serbia": rf"সার্বি{_YA}া|serbia|saarbiyaa",
    "poland": r"পোল্যান্ড|poland|polyaanD|polyand",
    "croatia": rf"ক্রো{_YA}েশি{_YA}া|croatia|kroyeshiyaa",
    "japan": r"জাপান|japan|jaapaan",
    "korea": rf"কোরি{_YA}া|korea|koriyaa",
    "maldives": r"মালদ্বীপ|maldives|maaldwiip",
    "jordan": r"জর্ডান|jordan|jrDaan",
    "portugal": r"পর্তুগাল|portugal|prtugaal",
    "uk": r"যুক্তরাজ্য|লন্ডন|ইংল্যান্ড|united kingdom|\buk\b|london",
    "canada": r"কানাডা|canada|kaanaaDaa",
    "australia": rf"অস্ট্রেলি{_YA}া|australia",
    "brunei": r"ব্রুনাই|brunei|brunaai",
    "mauritius": r"মরিশাস|mauritius|morishaas",
    "russia": rf"রাশি{_YA}া|russia|raashiyaa",
    "germany": r"জার্মানি|germany|jaarmaani",
    "bulgaria": rf"বুলগেরি{_YA}া|bulgaria",
    "hungary": r"হাঙ্গেরি|hungary",
    "libya": rf"লিবি{_YA}া|libya",
    "iraq": r"ইরাক|\biraq",
}
_PB_INTENTS = {
    "visa-check": r"ভিসা\s*(চেক|যাচাই|স্ট্যাটাস|দেখ)|visa[\s-]*(check|status)|bhisaa[\s-]*(cek|chek|check|jaacaai)",
    "cost": r"খরচ|টাকা\s*লাগ|\bcost|khrc|khoroch",
    "salary": r"বেতন|salary|wage|betn|beton",
    "work-visa": rf"ও{_YA}ার্ক|কাজের\s*ভিসা|work[\s-]*(visa|permit)|oyaark|kaajer[\s-]*bhisaa",
    "job": r"চাকরি|চাকুরি|\bjobs?\b|caakri",
    "iqama": r"আকামা|ইকামা|iqama|aakaamaa",
    "law": r"আইন|\blaws?\b|aain",
}
import re as _re
_PB_C = {k: _re.compile(v, _re.I) for k, v in _PB_COUNTRIES.items()}
_PB_I = {k: _re.compile(v, _re.I) for k, v in _PB_INTENTS.items()}


def _country_intents(text: str) -> set:
    t = unquote(text or "").replace("-", " ")
    cs = [c for c, r in _PB_C.items() if r.search(t)]
    ins = [i for i, r in _PB_I.items() if r.search(t)]
    return {(c, i) for c in cs for i in ins}


def intent_guard(site_id: str, existing: list, limit: int = 2):
    """probashiinfo: text -> (label, examples) when `limit`+ published posts already target the same
    country + intent. It never touches existing posts; it only stops writing more of them."""
    if site_id != "probashiinfo":
        return lambda text: None
    posts = {}
    for a in existing or []:
        for ci in _country_intents(f"{a.get('title', '')} {a.get('slug', '')}"):
            posts.setdefault(ci, []).append(a.get("slug") or a.get("title", ""))

    def check(text: str):
        for ci in sorted(_country_intents(text)):
            got = posts.get(ci, [])
            if len(got) >= limit:
                return (f"{ci[0]} + {ci[1]}", f"{len(got)} posts e.g. /{got[0]}/")
        return None
    return check


def _covers(title_tokens: set, core: set) -> bool:
    """Every topic word of the query appears in the title (prefix match covers speak/speakers, user/users)."""
    stem = lambda w: (w[:-1] if len(w) > 3 and w.endswith("s") else w)[:5]
    have = {stem(w) for w in title_tokens}
    return all(stem(w) in have for w in core)



def datapage_avoid(site_id: str) -> list:
    """Titles owned by probashiinfo data pages (one query = one URL): never write a competing post."""
    if site_id != "probashiinfo":
        return []
    try:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "probashi_datapages.json")
        return json.load(open(p, encoding="utf-8")).get("titles", [])
    except Exception:
        return []


def ranked_guard(site_id: str):
    """probashiinfo: a function text -> (query, url) when an existing page already ranks in the top 20 for a
    query that `text` would target (Search Console, data/gsc_<site>.json). Writing a new post there splits
    the ranking between two of our own pages (one query = one URL) — improve the ranking page instead."""
    if site_id != "probashiinfo":
        return lambda text: None
    try:
        g = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", f"gsc_{site_id}.json"), encoding="utf-8"))
    except Exception:
        return lambda text: None
    owned = {}
    for page in g.get("pages", []):
        for q in page.get("queries", []):
            if q[3] <= 20 and q[1] >= 10 and q[0] not in owned:
                owned[q[0]] = page["url"]
    qs = list(owned)

    qtw = [(q, _topic_words(q)) for q in qs if len(_pipe._tokens(q)) >= 2]  # a bare name ("সার্বিয়া") is too broad

    def check(text: str):
        # compare topic words only (country, subject) — generic words like "যেতে কত টাকা লাগে" match everything.
        # Bangla inflections are folded first ("ভিসায়" = "ভিসা", "সৌদির" = "সৌদি").
        tw = _topic_words(text)
        if not tw:
            return None
        for q, w in qtw:
            if not w:
                continue
            inter = _fuzzy_overlap(w, tw)
            union = len(w) + len(tw) - inter
            if inter == len(w) == len(tw) or (len(w) >= 3 and inter == len(w)) or (union and inter / union >= 0.75):
                return (q, owned[q])
        return None
    return check

def drip_site(site: dict):
    if STYLE:
        site = dict(site, tone=f"{site['tone']} STYLE FOR THIS BATCH: {STYLE}")
    existing = store.list_articles(site["id"])
    have = len(existing)
    target = _target_for(site["id"])
    if have >= target:
        log(f"[{site['id']}] at target ({have}/{target}) — skip")
        return 0
    n = min(PER_RUN, target - have)
    dedupe = DEDUPE_UPDATE and site.get("publish_target") != "wordpress"
    published = [a for a in existing if (a.get("status") or "published") == "published"]
    refreshed_ids: set = set()

    def try_refresh(planned: str, a: dict) -> bool:
        """Rewrite `a` in place instead of publishing `planned`. True when it was refreshed."""
        if is_data_managed(site["id"], a.get("slug", "")):
            log(f"[{site['id']}] skip: near-duplicate of existing article '{a.get('title')}' "
                f"(data-managed page, kept live by forbes_refresh.py) — planned: {planned}")
            return False
        if a.get("id") in refreshed_ids or _age_days(a) < REFRESH_MIN_DAYS:
            # keep site-autopilot's wording: a dedupe skip is not a pipeline failure
            log(f"[{site['id']}] skip: near-duplicate of existing article '{a.get('title')}' "
                f"(refreshed {_age_days(a):.0f}d ago) — planned: {planned}")
            return False
        t2 = _refresh_title(a)
        try:
            art = generate_article(site, t2, replace={"id": a["id"], "slug": a["slug"]})
        except Exception as e:
            log(f"[{site['id']}] ❌ refresh /{a.get('slug')} — {e}")
            return False
        refreshed_ids.add(a["id"])
        log(f"[{site['id']}] ♻️  REFRESHED (dedupe) /{a['slug']} → {art['title']} ({art['word_count']}w) ← planned: {planned}")
        return True
    avoid = [a.get("title", "") for a in existing] + [a.get("keyword", "") for a in existing]
    # published slugs too ("check-saudi-arabia-visa-status-online" → words): the topic picker
    # must never re-suggest a page we already have under a different headline
    avoid += [unquote(a.get("slug") or "").replace("-", " ") for a in existing if a.get("slug")]
    avoid += datapage_avoid(site["id"])
    try:  # never reuse a hero photo another article already has
        from modules import image as _img
        _img._USED.update(a.get("image_url") for a in existing if a.get("image_url"))
    except Exception:
        pass
    # Real demand first: Search Console / Bing AI queries (data/demand_<site>.json) that no
    # existing article answers yet. Covered = an existing title holds all the query's topic words.
    demand_titles = []
    demand_used = []
    duplicate_seen = False
    conflicts = []
    _rank, _intent = ranked_guard(site["id"]), intent_guard(site["id"], existing)
    ranked = lambda text: _rank(text) or _intent(text)
    if not SEED:
        try:
            dq = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", f"demand_{site['id']}.json"),
                                encoding="utf-8")).get("queries", [])
        except Exception:
            dq = []
        have_tok = [_pipe._tokens(t) for t in avoid if t]
        for q in dq:
            if len(demand_titles) >= n:
                break
            core = _topic_words(q["q"])
            # a search for our own brand ("countly analytics" = the Countly company) is not a topic to write
            if any(b in q["q"].lower() for b in _BRANDS):
                continue
            if not core or any(_covers(h, core) for h in have_tok) or _pipe.too_similar(q["q"], avoid + demand_titles):
                continue
            own = ranked(q["q"])
            if own:
                log(f"[{site['id']}] skip demand (already covered: {own[1]} for \"{own[0]}\"): {q['q']}")
                continue
            seed = (f"Write the article that directly answers this REAL search query: \"{q['q']}\" "
                    f"({q.get('impr', '?')} searches/AI citations seen). The title must use the query's own words "
                    f"and promise the specific answer.")
            log(f"[{site['id']}] demand seed: {q['q']}")
            demand_used.append(q['q'])
            got = suggest_titles(site, count=1, seed=seed, avoid=avoid + demand_titles)
            demand_titles += got
            have_tok.append(core)  # one article per query even if the title drifts
        n -= len(demand_titles)
    cov = None if SEED else _coverage(site["id"])
    if n <= 0:
        titles = []
    elif cov:
        seen = [a.get("title", "") for a in existing]
        titles = []
        for _ in range(n):
            seed = coverage_seed(cov, seen + titles)
            if not seed:
                log(f"[{site['id']}] coverage complete — normal topic")
                titles += suggest_titles(site, count=1, seed=SEED, avoid=avoid + titles)
                continue
            log(f"[{site['id']}] coverage seed: {seed[:110]}")
            got = []
            for wait in (0, 20, 45):  # free LLM chain sometimes returns nothing when rate-limited
                if wait:
                    time.sleep(wait)
                got = suggest_titles(site, count=1, seed=seed, avoid=avoid + titles)
                if got:
                    break
            titles += got
    else:
        titles = []
        for wait in (0, 20, 45):  # free LLM chain sometimes returns nothing when rate-limited
            if wait:
                time.sleep(wait)
            titles = suggest_titles(site, count=n, seed=SEED, avoid=avoid)
            if titles:
                break
    titles = demand_titles + titles
    log(f"[{site['id']}] planning {len(titles)} new ({have}/{target})" + (f" [seed: {SEED}]" if SEED else ""))
    done = 0
    for t in titles:
        own = ranked(t)
        if own:
            log(f"[{site['id']}] skip title (already covered: {own[1]} for \"{own[0]}\"): {t}")
            continue
        if dedupe:
            m = match_existing(t, published)
            if m and is_data_managed(site["id"], m.get("slug", "")):
                m = None  # never rewrite a data page; the writer's own near-duplicate guard still applies
            if m:
                duplicate_seen = True
                conflicts.append(m.get("title", ""))
                if try_refresh(t, m):
                    done += 1
                continue
        # One retry: a rejected draft (thin, wrong language, all providers briefly
        # rate-limited) usually succeeds on a second pass.
        for attempt in (1, 2):
            try:
                # The 900-word floor exists to catch truncated stubs. On the retry a complete
                # 780+ word draft is accepted, so one slightly short article (e.g. when the main
                # LLM is out of quota and a smaller fallback writes it) does not fail the whole run.
                _pipe.MIN_PUBLISH_WORDS = 900 if attempt == 1 else 780
                art = generate_article(site, t, log=lambda m, sid=site["id"]: log(f"[{sid}] {m.strip()}")
                                       if any(k in m for k in ("grounding", "humanizer", "brief")) else None)
                done += 1
                log(f"[{site['id']}] ✅ {art['title']} ({art['word_count']}w)")
                break
            except Exception as e:
                log(f"[{site['id']}] ❌ {t} — {e}" + (" — retrying" if attempt == 1 else ""))
                if "near-duplicate" in str(e):
                    duplicate_seen = True
                if attempt == 1 and "near-duplicate" in str(e) and dedupe:
                    # the writer converged on an existing page's title: refresh that page instead
                    clash = str(e).split("'")[1] if "'" in str(e) else ""
                    prefix, suffix = "near-duplicate of existing article '", "' — skipping"
                    msg = str(e)
                    if msg.startswith(prefix) and msg.endswith(suffix):
                        clash = msg[len(prefix):-len(suffix)]
                    conflicts.append(clash)
                    m = match_existing(clash, published) if clash else None
                    if m and try_refresh(t, m):
                        done += 1
                    break
                if attempt == 1 and "near-duplicate" in str(e):
                    # the same title would clash again — ask for a different angle instead
                    avoid.append(t)
                    t = (suggest_titles(site, count=1, seed=SEED, avoid=avoid + titles) or [t])[0]
    # Daily D1 workflow only: a stuck demand query can produce the same duplicate every day.
    # Try at most two other topics, and only when this site published nothing because of duplicates.
    if done == 0 and duplicate_seen and os.getenv("DRIP_DUPLICATE_FALLBACK", "0") == "1":
        fb_avoid = list(avoid) + list(titles) + [c for c in conflicts if c] + demand_used
        try:
            fb_demand = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data",
                                                    f"demand_{site['id']}.json"), encoding="utf-8")).get("queries", [])
        except Exception:
            fb_demand = []
        fb_cov = None if SEED else _coverage(site["id"])
        existing_tok = [_pipe._tokens(t) for t in fb_avoid if t]

        def demand_options():
            opts = []
            toks = list(existing_tok)
            for q in fb_demand:
                query = (q.get("q") or "").strip()
                if not query or query in demand_used:
                    continue
                core = _topic_words(query)
                if any(b in query.lower() for b in _BRANDS):
                    continue
                if not core or any(_covers(h, core) for h in toks):
                    continue
                if _pipe.too_similar(query, fb_avoid) or ranked(query) or match_existing(query, published):
                    continue
                # Avoid close variants of the query that just failed.
                if any(len(core & _topic_words(d)) >= max(1, len(core) - 1) for d in demand_used):
                    continue
                opts.append(query)
                toks.append(core)
                if len(opts) >= 40:
                    break
            return opts

        options = [] if SEED else demand_options()
        if options:
            # Rotate alternatives by date so a different topic gets a chance on another day.
            offset = datetime.now().toordinal() % len(options)
            options = options[offset:] + options[:offset]

        def demand_seed():
            if not options:
                return ""
            query = options.pop(0)
            return (f'Write the article that directly answers this REAL search query: "{query}". '
                    "The title must use the query's own words and promise the specific answer.")

        for fb in range(2):
            fb_seed = SEED
            if not SEED:
                prefer_coverage = fb_cov and (fb == 0 or not options)
                if prefer_coverage:
                    fb_seed = coverage_seed(fb_cov, [a.get("title", "") for a in existing] + list(titles)
                                            + [c for c in conflicts if c])
                if not fb_seed:
                    fb_seed = demand_seed()
            fb_seed = ((fb_seed + " ") if fb_seed else "") + (
                "Choose a substantially different subject from these rejected or existing topics: "
                + "; ".join(dict.fromkeys([*demand_used, *titles, *[c for c in conflicts if c]]))[:1200]
            )
            log(f"[{site['id']}] duplicate fallback {fb + 1}/2: {fb_seed[:160]}")
            try:
                got = suggest_titles(site, count=1, seed=fb_seed, avoid=fb_avoid)
                if not got:
                    continue
                alt = got[0]
                fb_avoid.append(alt)
                if (ranked(alt) or match_existing(alt, published)
                        or _pipe.too_similar(alt, [c for c in fb_avoid[:-1] if c])):
                    log(f"[{site['id']}] skip fallback title (already covered): {alt}")
                    continue
                _pipe.MIN_PUBLISH_WORDS = 900
                art = generate_article(site, alt, log=lambda m, sid=site["id"]: log(f"[{sid}] {m.strip()}")
                                       if any(k in m for k in ("grounding", "humanizer", "brief")) else None)
                done += 1
                log(f"[{site['id']}] ✅ {art['title']} ({art['word_count']}w)")
                break
            except Exception as e:
                log(f"[{site['id']}] ❌ fallback — {e}")
                if "near-duplicate" not in str(e):
                    # Don't spend more quota on provider outages or other generation failures.
                    break
    log(f"[{site['id']}] drip done +{done} → {have + done}/{target}")
    if done == 0:
        _FAILED.append(site["id"])
    return done


# Sites that were below target but published nothing — makes the run exit non-zero so
# a dead LLM key shows up as a red CI run instead of weeks of silent "success".
_FAILED: list[str] = []


def main():
    if SITE == "all":
        # `all` only touches sites with drip_enabled != false. Sites turned off here
        # (or covered by their own dedicated task, e.g. probashiinfo) are skipped.
        sites = [s for s in store.load_sites() if s.get("drip_enabled", True)]
    else:
        # Explicit site arg always runs, even if drip_enabled is false (dedicated tasks).
        sites = [s for s in store.load_sites() if s["id"] == SITE]
    if not sites:
        log(f"unknown site '{SITE}'")
        return
    total = sum(drip_site(s) for s in sites)
    log(f"=== run complete: +{total} article(s) ===")
    if _FAILED:
        log(f"FAILED: no article published for {', '.join(_FAILED)}")
        sys.exit(1)


if __name__ == "__main__":
    _parse_cli(sys.argv)
    _apply_tag()
    main()

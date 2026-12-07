# SEO changelog — night of 7 Dec 2026 (Europe/Budapest)

Owner request (Ahmed, 7 Dec 2026 01:49): fix and grow visapoint.net, infkey.com, gccguide.com, countly.net.
Scope of this file: those four AutoBlog sites. All content edits are **D1 row edits** in
`autoblog-content` (58dacf96-c574-4f0b-88e6-3005d895eb90). **No Worker deploy, no slug change, no code change.**
Pages pick up D1 edits after the data cache (15 min) + HTML edge cache (30 min).

## 1. Diagnosis (why Google sends ~0 clicks)

| site | Google trend (GSC, half-months) | URL Inspection sample | verdict |
|---|---|---|---|
| visapoint.net | 1–15 Oct 58 clicks / 3,225 impr → 16 Oct onwards 0–2 clicks / 30–85 impr | home = indexed; `/passport/austria`, `/south-korea-visa-2026-…` = **Discovered – currently not indexed** | new-domain honeymoon then site-level quality demotion |
| gccguide.com | 1–31 Oct 18 clicks / 5,956 impr → Nov–Dec 0 clicks / 10–27 impr | home indexed; articles **Crawled – currently not indexed** | same |
| countly.net | never had Google traffic (max 584 impr / half-month in Aug) | home indexed | Google never trusted it; Bing does (≈130–200 clicks/wk) |
| infkey.com | 14 impressions ever | `/models/openai-gpt-4o` = **URL is unknown to Google** | Google not crawling the 431 model pages |

Technical checks that are **fine** (not the cause): all 4 verified in GSC (siteOwner), home 200, robots 200,
self-canonicals, no noindex, `www` → apex 301, `http` → `https` 301 (checked from the PC; the box's proxy
returns a fake 500 on port 80 — ignore), sitemaps read by Google 2026-12-05 with 0 errors
(visapoint 616, infkey 512, countly 1,049, gccguide 195+439 URLs).

Root cause: **site-level quality signals**. Each site receives 2 LLM-written articles/day from the drip,
with heavy keyword cannibalisation and facts that contradict each other. Example found tonight (countly):
≥10 "richest people in the world 2026" articles, each giving Elon Musk a different net worth
($240B, $839B, $1.1T…), and 57 country pages that say "Live Forbes, auto-updated" but were frozen in July 2026.
Google's helpful-content / scaled-content systems demote this pattern; Bing still ranks it.

infkey / countly GA drops (infkey 100+/day in early Nov, countly −26 %) were Direct traffic (bot-like
Singapore/China sessions, see earlier reports); organic was never the source.

## 2. What went live (7 Dec 2026, ~02:00–02:10 Budapest)

### countly.net — real Forbes data refresh (Forbes Real-Time Billionaires API, retrieved 7 Dec 2026 ~01:55)
1. `/richest-people-in-the-world-2026-net-worth-rankings-trends` (id `922637ae7b91`, Countly's top Bing page,
   2,491 impr/wk, CTR 0.36 %): **full rewrite** — top-25 table, industry/country split, richest women, FAQ,
   schema (`dateModified`, `citation`), new title/meta. Removed the fabricated "verified against Forbes and
   Bloomberg on 6 Nov" claim and the wrong $240B figure. Builder: `docs/seo-night-2026-12-07/build_richest.py`.
2. **56 country pages** (`top-N-richest-people-in-<country>-2026`, `richest-people-in-<country>-2026-…`):
   new quick answer + "Updated 7 Dec 2026" box with today's top 10, billionaire count, combined worth,
   world rank; new meta description; FAQ + JSON-LD answers for "who is the richest…/how many billionaires…"
   updated. Old profiles kept, with a note that they are a mid-2026 snapshot. Skipped: Bangladesh (no Forbes
   billionaires) and Dubai (city, no citizenship mapping). Builder: `build_countries.py`.
3. **10 overlapping world-level pages** got a prepended `#live-update-world` box (today's top 5 / by-country /
   top-10 women) linking to the canonical world page — reduces contradictory numbers and consolidates
   internal links without touching slugs: richest-man-in-the-world-2026-musk-839b…, richest-billionaires-in-the-world-2026…,
   richest-billionaires-2026-top-10-net-worth-ai-shift, …-updated-top-20…, …-net-worth-ranking-biggest-gains,
   forbes-billionaires-list-2026-top-10-richest-ranked, richest-tech-founders-2026-elon-musk-1-1t…,
   richest-tech-billionaires-2026-10-surprising-shifts, billionaire-wealth-by-country-2026-16t-richest-hold,
   richest-women-in-the-world-2026-complete-list-net-worth.

### All four sites
- **IndexNow**: the shared key file `/7cb730425493bd6250188aee25110d83.txt` (web/public) already serves 200 on
  visapoint, infkey, countly and gccguide, so the "no IndexNow key" note was wrong. Submitted every sitemap URL:
  visapoint 617, infkey 505, countly 1,050, gccguide 443 → api.indexnow.org HTTP 200.
- **GSC**: submitted `https://gccguide.com/sitemap-holidays.xml` (was never submitted); resubmitted countly sitemap.xml.

## 3. Rollback
- Country pages + world page: run `docs/seo-night-2026-12-07/ROLLBACK-countly-richest.js` with the Cloudflare
  API `execute` tool (restores title, meta, excerpt, body, faq, schema, word_count, reading_time, tags from the
  backups taken before the edit: `backup-countly-*.json`).
- Callout boxes: `ROLLBACK-countly-world-callouts.js` strips the leading `#live-update-world` div.
- IndexNow / sitemap submissions need no rollback.

## 4. Verification
- D1: every UPDATE returned `changes: 1` (57 + 10 rows).
- Live 02:15: `/top-100-richest-people-in-russia-2026`, `/richest-man-in-the-world-2026-musk-839b-…`,
  `/richest-people-in-india-2026-top-10-…`, `/billionaire-wealth-by-country-…`, `/richest-women-…` show the new
  box; remaining pages refresh as the 30-min edge cache expires.

## 5. Growth plan (next steps)
- **Stop the cannibalisation at the source**: the drip keeps writing new "richest/billionaires 2026" and
  "X visa check" variants. Add a "topic already covered → update the existing page" guard in `generator/`
  (needs a code change + Actions run; not done tonight).
- **Make "Live Forbes, auto-updated" true**: a daily job that rewrites the `#live-update` box from the Forbes
  API (same logic as `build_countries.py`). Cheap, real data, keeps 57 pages fresh for Bing.
- **Prune for Google**: noindex the ~120 thin (<800 words) / `is_mock` articles (countly 91, infkey 17,
  visapoint 11) through `seo_pruning` once the web code reads it for articles (today only ninetymins does).
- **gccguide**: fact-check `big-ticket-abu-dhabi-2026-…` (Bing query "big ticket" 129 impr, pos 6; page has
  unverifiable claims, e.g. series ticket caps); the holiday template cuts the meta description mid-word.
- **visapoint**: `/visa-check/*` is the winning template on Bing (kuwait 167 impr/8 clicks, south-korea 154/3);
  extend to more countries only from official portals.
- **infkey**: Google has never seen `/models/*`; needs external links (directories, GitHub README, Reddit) —
  outreach drafts only, nothing sent.

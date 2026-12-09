# SEO changelog (AutoBlog)

## 2026-12-07 — dedupe-to-update, Forbes daily refresh, noindex thin posts, caps 1000 (owner-approved)

Approved by Ahmed on 7 Dec 2026 ("হ্যাঁ, AutoBlog master-এ চারটাই করো").
Earlier work that night (Countly world and country Forbes pages, gccguide and VisaPoint metas, IndexNow) is on branch
`seo/night-2026-12-07-countly-forbes` → `docs/SEO-CHANGELOG-2026-12-07.md`.

| # | Change | Files | Live when |
|---|--------|-------|-----------|
| 1 | **Topic dedupe → update.** Before writing, `drip.py` matches each planned title against the site's published posts (title, keyword, slug words; best word-overlap ≥ 0.65). On a match it rewrites that post in place (same id + slug) instead of publishing a competing URL. It also does this when the writer itself hits "near-duplicate of existing article". Posts rewritten < 21 days ago are skipped. | `generator/drip.py` | next drip run (15:00 UTC) |
| 2 | **Daily Forbes refresh** of Countly's live "richest people" boxes: the world top 25 plus 56 country pages and 10 world-level callouts. Fail-safe: a bad or old fetch writes nothing. These pages are now *data-managed*, so drip/content_update never LLM-rewrite them. | `generator/forbes_refresh.py`, `generator/modules/data_managed.py`, `generator/content_update.py`, `.github/workflows/forbes-refresh.yml` | daily 06:40 UTC |
| 3 | **Article noindex support**: slugs in D1 `seo_pruning` get `noindex, follow` and leave the sitemap. 66 thin/placeholder posts listed (countly 28, walvi 15, infkey 23). | `web/src/lib/data.ts`, `web/src/app/s/[site]/[slug]/page.tsx`, `web/src/app/sitemap.ts`, `docs/seo-noindex-2026-12-07.{json,sql}`, `…-ROLLBACK.sql` | when each site Worker is next deployed from master (infkey already noindexes all articles) |
| 4 | **Caps 500 → 1000** for VisaPoint (walvi) and Countly. | `.github/workflows/autoblog-drip.yml` (`DRIP_TARGET_OVERRIDES`, countly lines) | next drip run |

Rule for the noindex list: published AND (word_count < 800 OR is_mock = 1) AND < 10 impressions (GSC Sep–Dec 2026 + Bing 120 days). Pages refreshed by the Forbes job are excluded.

## 2026-12-07 (later) — VisaPoint edge noindex (no Worker deploy)

VisaPoint's live Worker is an API upload (`canonical-20261122-v2`, version `6e0d9cdb-589c-4f36-b8b6-be8ef23fa78c`) that cannot be confirmed against master, so master was **not** deployed. Instead a Cloudflare response-header Transform rule, modelled on makercrown's `mc_noindex_templated_20261207`, adds `X-Robots-Tag: noindex, follow` for exactly the 15 thin VisaPoint URLs in `docs/seo-noindex-2026-12-07.json`.

* Zone: visapoint.net
* Ruleset (phase `http_response_headers_transform`): `4688d07082f04784b073eff7ef030eaa`
* Rule id: `f7a5a6ef8c2040b0b6153a1fad8a2f8a`
* Rule ref / label: `vp_noindex_thin_20261207`
* Verified live 7 Dec 2026 ~02:51 Europe/Budapest: all 15 URLs (and their trailing-slash 308s) return `X-Robots-Tag: noindex, follow`. Controls that do **not** carry the header: `/`, `/saudi-visa-status-2026-official-check-guide`, `/visa-check/uae` (destination of the one 308 in the list), and two other visa-check redirects.

**Rollback:** disable or delete that one rule (see `docs/RUNBOOK.md`). Do not delete the whole ruleset if later rules are added.

## 2026-12-07 (night, SE-27) — weekly automation

* `boost-top.yml` now also runs **weekly (Mon 04:40 UTC) with apply, 30 articles**. Before this it only ran by hand. It strengthens the Worker-site articles Google/Bing already show: query-matched title and description, quick answer, FAQ, and incoming links. Forbes data-managed pages are skipped. The previous article fields are uploaded as a `boost-backup` artifact (90 days), so each change can be rolled back.
* New `seo-weekly-report.yml` (Mon 04:10 UTC) → `docs/reports/seo-weekly-<date>.md`: week vs previous week per site, plus striking-distance pages (position 4–20, ≥ 30 impressions, CTR under half the usual for that position). First report: `docs/reports/seo-weekly-2026-12-07.md`.
* probashiinfo keeps its own weekly `probashi-ctr.yml` (Tue). Hand-written overrides were applied on 7 Dec 01:01–01:20 UTC.
* Rollback: revert the commit, or disable the workflow in Actions.

## 2026-12-07 (early morning, SE-27 "do all") — merges, hubs check, ninetymins h2h

- **probashiinfo duplicate merges (live).** Workflow `probashi-merge-se27.yml` apply run 47749104999; backup artifact `se27-merge-backup-47749104999` (posts 2750/3034/4131/5173 + snippet-before.json, 90 days).
  - Mauritius: kept `/mauritius-work-permit-visa-cost-2026/` (5173); `/mauritius-work-permit-2026/` (4131, fabricated figures, nothing carried over) → 301 + draft. Added a sourced section: minimum wage 17,745 rupees from 1 Jan 2026 (GN No. 8 of 2026, labour.govmu.org) ≈ ৪৭,৪০০ টাকা; the "~২ লাখ টাকা" claim is corrected.
  - Romania: kept `/reaamaaniyaa-oyaark-bhisaa-2026-betn-khrc-o-shj-gaaidd/` (3034); the Bangla slug `রোমানিয়া-যেতে-কত-টাকা-লা` (2750) → 301 + draft. Added minimum wage 4,325 lei from 1 Jul 2026 (HG 146/2026, mmuncii.gov.ro) and the Middle East → Romania steps (IGI aviz de muncă → D/AM visa).
  - Redirects go through the existing Code Snippets "AutoBlog 301 redirects" snippet (id 10), now matched case-insensitively. Rank Math redirections have no REST API.
  - Verified: both duplicates return 301 (upper- and lowercase %-encoding); the keepers show the new sections.
  - Rollback: restore posts from the artifact JSON, put the snippet back to snippet-before.json, republish 4131/2750.
  - Indexing: GSC sitemap_index was already re-read today. There's no probashiinfo IndexNow key and the GSC API can't request indexing.
- **Hubs and related posts.** Audit only, no deploy. Every Worker site already has indexable hubs in its sitemap plus a related block on articles: visapoint /guides + /countries, countly /topic/*, gccguide /country/*. InfKey articles are noindex by design, so no topic hubs. coloursofbangladesh is served by the banglatimeline Worker (skip list), so it's skipped.
- **Homepage UI/CWV.** No change. visapoint: live 6e0d9cdb is an API upload with no source parity, so no deploy. countly: TTFB ~0.3 s, the first image is a 40 px logo, the rest are lazy. PSI quota was exhausted, so no lab score was taken.
- **ninetymins sitemap-h2h.** There are no h2h pages (/h2h → 404) and the index never listed the sitemap, so the GSC submission was deleted (it had 1 error). Rollback: resubmit `https://ninetymins.com/sitemap-h2h.xml`. Other sitemaps untouched.

## 2026-12-09 (day) — "fix it yourself" run: coloursofbangladesh bazar, ninetymins, countly

- **coloursofbangladesh /bazar (Worker `banglatimeline`).** TCB switched to scanned-image PDFs on 7 Dec (no text layer), so the PDF parser got nothing for 7 and 8 Dec (live data stopped at 6 Dec). New hourly workflow `.github/workflows/cob-bazar-ocr.yml` + `cob-bazar-ocr/` OCRs the scans (tesseract `ben`, cross-checked against the printed monthly/yearly % columns), and posts the checked rows to the Worker (`/api/bazar-pending`, `/api/bazar-ingest`, in the COB repo branch `fix/bazar-ocr-20261209`, commit 12fe58e). Run 48208656820 ingested 62/64 rows each for 2026-12-07 and 2026-12-08 (rows that disagree with TCB's printed % are skipped, not guessed). Live: `/bazar/chal` and a cache-busted `/bazar` show 8 Dec; the cached `/bazar` follows within the 1 h edge TTL. Rollback: disable the workflow; revert 12fe58e and redeploy the previous banglatimeline version.
- **ninetymins.** GSC: the match URLs are "Discovered – currently not indexed" (never crawled), the pages themselves are fine (200, self canonical, index,follow). Causes found: cold render 2–3 s because match pages had a 30 s edge TTL, and 74 cricket match pages in `sitemap-matches-window.xml` sat under `/league/cricket-*` hubs that nothing linked to. Deployed from branch `seo/nm-sitemap-slim-20261126` (commit 2dd3ae7): `/cricket` now links every cricket tournament hub plus its upcoming matches; match edge TTL 5 min (the page polls live data client-side); readable date in match titles (13 Dec 2026 instead of 2026-12-13). Version 661bb00d. Rollback: `wrangler versions deploy ea41f12c-6c13-4cc0-a0e3-259fdacfe52f@100%`. Sitemap matches-window resubmitted in GSC; IndexNow sent for 88 URLs. Other sitemaps untouched.
- **countly.** Compared everything linked on the site with the sitemaps: the only indexable pages missing were `/about` and `/disclaimer`; the other ~30 are intentionally noindex (seo_pruning) and stay out. Added both to `sitemap-hubs.xml` (branch `seo/countly-20261120`, commit 1358f27, built on b35302f), version 557998f0. Rollback: `wrangler versions deploy f536c716-5de9-4c6a-be85-95bd22c0eb65@100%`. Sitemap resubmitted in GSC, IndexNow sent (about, disclaimer, sitemap-hubs).

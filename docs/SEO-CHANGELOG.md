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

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

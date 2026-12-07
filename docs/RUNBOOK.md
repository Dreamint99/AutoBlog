# AutoBlog runbook — SEO controls (added 7 Dec 2026)

## Drip caps
* The CLI target (`drip.py <site|all> N TARGET`) is the default cap.
* `DRIP_TARGET_OVERRIDES="walvi=1000,countly=1000"` (set in `autoblog-drip.yml`) raises the cap per site.
* "have" counts every row, including redirects and drafts.

## Dedupe → update (drip.py)
* `DRIP_DEDUPE_UPDATE=0` turns it off. `DRIP_DEDUPE_THRESH` sets the threshold (default 0.65, best-scoring match wins). `DRIP_REFRESH_MIN_DAYS` sets the minimum age before a rewrite (default 21).
* Log lines: `♻️  REFRESHED (dedupe) /slug …` means it counts as published. `skip: near-duplicate of existing article '…'` matches the pattern site-autopilot treats as a dedupe skip, not a crash.
* A run where every title was deduped and skipped still prints `FAILED: no article published for <site>`, the same as before.
* WordPress sites (probashiinfo) are not affected.

## Forbes refresh (forbes_refresh.py)
* Manual run: `cd generator && python forbes_refresh.py --dry-run`, or Actions → "Countly Forbes real-time refresh" → dry_run.
* It writes nothing (exit 0, `SKIP:` line) when any of these is true:
  * the fetch fails;
  * the feed has < 2,000 people;
  * #1 is < $100B;
  * the data is > 48 h old;
  * a rendered page would carry a duplicate box.
* Pages are listed in `modules/data_managed.py`. drip and content_update never rewrite them.
* Rollback of a bad write: restore from `docs/seo-night-2026-12-07/` backups (branch `seo/night-2026-12-07-countly-forbes`). Then disable the workflow.

## Noindex thin posts (seo_pruning)
* Noindex a post: `INSERT INTO seo_pruning (site_id, slug, reason, evidence, applied_at) VALUES (…)`.
* Re-index a post: `DELETE FROM seo_pruning WHERE site_id=… AND slug=…`.
* Undo the 7 Dec batch: `npx wrangler d1 execute autoblog-content --remote --file ../docs/seo-noindex-2026-12-07-ROLLBACK.sql` (from `web/`).
* Takes effect within about 1 h (D1 read cache) + 30 min (edge cache), once the site Worker runs master code ≥ this commit.
* If a pruned post is later rewritten and is good, delete its row so it can be indexed again.

## VisaPoint edge noindex (`vp_noindex_thin_20261207`)

The 15 thin VisaPoint (walvi) URLs are noindexed at the Cloudflare edge, not by a Worker deploy.

* Zone: visapoint.net (`3070f468b5a3017fd88b20d306fedd4b`)
* Ruleset: `4688d07082f04784b073eff7ef030eaa` (phase `http_response_headers_transform`, name `default`)
* Rule id: `f7a5a6ef8c2040b0b6153a1fad8a2f8a`
* Ref: `vp_noindex_thin_20261207`
* Action: set response header `X-Robots-Tag: noindex, follow`
* Match: apex or www, exact paths (with and without a trailing slash) listed in `docs/seo-noindex-2026-12-07.json` for `site_id=walvi`. One of those slugs, `/how-to-check-uae-visa-status-online-2026-step-by-step-guide`, already 308s to `/visa-check/uae`; the header is on the 308 only, not on the Visa Check page.

**Rollback** (either is enough; the D1 `seo_pruning` rows can stay):

1. Dashboard: Rules → Transform Rules → Modify Response Header → disable or delete `vp_noindex_thin_20261207`.
2. API: `DELETE /zones/3070f468b5a3017fd88b20d306fedd4b/rulesets/4688d07082f04784b073eff7ef030eaa/rules/f7a5a6ef8c2040b0b6153a1fad8a2f8a`
   or PATCH that rule with `enabled: false`.

Do not deploy AutoBlog master to the visapoint Worker unless the live upload (`6e0d9cdb-589c-4f36-b8b6-be8ef23fa78c`) has been reviewed.

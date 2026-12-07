# SEO changelog

Newest first. All times are Europe/Budapest (UTC+1). Each entry lists what changed, why, the URLs, how to roll back, and how it was verified.

## 2026-12-07 overnight, part 2 (Grok Bot)

### makercrown.com: noindex templated pages (live)
- Cause of the −98% Google drop: after the domain move on 22 Nov, Google indexed the site, then put pages into "Crawled – currently not indexed" (checked with URL Inspection; the homepage is still indexed). The sitemap lists 41,825 URLs on a weeks-old domain, mostly templates: 8,700 `/tool/*/alternatives`, 8,657 `/is-down/*`, 7,013 `/tool/*/is-free` and 4,745 `/compare/*`. Together those templates earned 743 impressions and 8 clicks between 20 Nov and 6 Dec. This is a site-quality signal, not a technical error.
- Fix: a Cloudflare response-header Transform Rule on zone f61862e55bd1d253ba32a2d03c7c7980 sends `X-Robots-Tag: noindex, follow` on those four templates. It does not apply to 9 pages that earned clicks or ≥20 impressions (4 `/is-down/` and 5 `/alternatives` pages; the list is in the rule expression). Tool, AI-model, category, founder, news and lab pages are untouched.
- Ruleset be1285183bd744059bacb57c8580dbcd (phase http_response_headers_transform), rule 3bbdb06c994c4c598b324f3f66168a99, ref `mc_noindex_templated_20261207`.
- Rollback: disable or delete that rule in Cloudflare → Rules → Transform Rules → Modify Response Header. No worker deploy was involved; the live worker is still d3bc7a9f-c520-4613-9274-8ab61b117ab1 (5 Dec).
- Verified live: alternatives, is-free, is-down and compare samples send the header; the kept pages, tool pages, home, /ai-news and categories do not.
- Not done: shrinking the sitemap needs a worker code change. The box copy of the code (0ea0da7, 30 Nov) is older than the live worker (versions from 1 Dec and 5 Dec, deployed from the PC), and GitHub main is older still (22 Nov). Deploying from the box would roll back the 5xx fixes, so this waits for the PC. Next step there: generate the sitemap only from tool, AI-model, category, lab, founder and news pages, and drop the four noindexed templates.

### findsoul.app: no content published (blocked)
- findsoul.app, www.findsoul.app and app.findsoul.app are all served by the same Worker, `soulmate-web` (api.findsoul.app is `soulmate-api`). Publishing pages there means redeploying the Soulmate app's worker, which the rules forbid. Needs a separate content host or Ahmed's OK.
- Finding: Google impressions come from numerology and time-zone tool pages at positions 40–75, not from marriage queries.

### qount.net: reviewed, no change needed
- Every sitemap page sampled returns 200 with a unique Bengali title, a meta description and a self-canonical. hreflang bn/en (`?lang=en`) is set correctly. Robots is open. Its traffic comes from blog posts at positions 3–8.

### probashiinfo.com: CTR batch 2 + Spain links (live)
- Titles: /oman-visa-2026/ (query "ওমানের ভিসা কবে খুলবে"), /saudi-arabia-to-europe/ (query "…কোন দেশে সহজে যাওয়া যায়"), /bangladeshi-migrant-population-2026/ (now "প্রায় ১ কোটি ৪২ লাখ").
- An "আরও পড়ুন" box linking the Spain article was appended to both Europe hubs (marker `data-pi-related="spain-2026"`). `wp_ctr.py` gained `append` / `append_marker`.
- Europe wage hub /iureaape-srbnimn-betn-2026-saashryii-5-desh/: the weekly CTR job had renamed it to "স্পেনের সর্বনিম্ন বেতন কত ২০২৬? ১,৩৮০ ইউরো" (outdated figure; it competed with the new Spain article). It now has a Europe-wide title again, with Spain €1,221 (BOE RD 126/2026) and Germany €13.90/h (2026). Body text corrected (runs 47727773243, 47728092328 and a follow-up): Spain table cell and paragraph now say €1,221; Germany paragraph, table and FAQ say €13.90/h (about €2,400/month); the FAQ no longer claims Germany has the highest minimum wage in Europe (Luxembourg does).
- Rollback: edit the override entries and re-run, or edit in WP admin; delete the `pi-related` div.

## 2026-12-07 overnight (Grok Bot), branch `seo/overnight-20261207`

### probashiinfo.com: CTR titles, H1 years, sourced updates (live)
- Code: `generator/wp_ctr.py` `--overrides` now also supports `post_title` (the visible H1) and a one-time `prepend` box guarded by `marker`, so re-runs do not duplicate it.
- Data: 6 new entries in `generator/data/ctr_overrides_probashiinfo.json`; the existing Malaysia work visa entry got the update box.
- Applied by workflow run 47726200510 (`probashi-ctr.yml`, overrides=true, ref `seo/overnight-20261207`).

| Page | Change | Why (GSC 8 Nov–5 Dec) |
|---|---|---|
| /রোমানিয়া-যেতে-কত-টাকা-লা/ | title + meta with the article's own total (৩.৫–৫.৫ লাখ) | 2,365 impr, CTR 1.5%, pos 5.3 |
| /দুবাই-যেতে-কত-টাকা-লাগে-২০/ | title + meta | 1,691 impr, CTR 0.6%, pos 4.8 |
| /se-di-aarbe-betn-2026-srbnimn-betn-o-smpuurnn-taalikaa/ | title matches query "সৌদি আরবে সর্বনিম্ন বেতন কত" | 1,530 impr, CTR 1.0%, pos 4.5 |
| /সাইপ্রাস-ভিসা/ | title, meta, H1 (2025 → 2026), fixed "পূর্ব ইউরোপে", added 2026 minimum wage box (€979 / €1,088, gov.cy + decree 427/2025) | 1,580 impr, CTR 1.6%; H1 said 2025, no salary data |
| /bangladesh-to-europe-work-visa-easy-countries-2025/ | H1 "(২০২৫ আপডেট)" → "(২০২৬ আপডেট)"; slug unchanged | H1 contradicted the 2026 title |
| /malaysia-kazer-visa-khoroch-2026/ | title + meta; Malaysia reopening box (govt cap Tk 1.54 lakh, BOESL zero-cost batch, RM 1,700); removed the unsourced "RM 2,500 minimum salary" sentence | Malaysia market reopened 26 Nov 2026 (BSS, TBS, Daily Star) |
| /maalyeshiyaa-oyaark-bhisaa-2026-khrc-betn-o-aabedn/ | same Malaysia reopening box | same |

Rollback:
- Titles and descriptions: the old values are in the live snapshot `seo/overnight-2026-12-07/` on the agent box. Restore by editing the override entry and re-running `probashi-ctr.yml` with overrides=true, or in WP admin → Rank Math.
- Update boxes: delete the `<div class="pi-update" data-pi-update="…">` block at the top of the post in WP admin.
- H1: edit the post title in WP admin.

Verified live 7 Dec ~02:04: all 7 return 200, have the new title/H1, show exactly one box where expected, and stay `index, follow`.

### probashiinfo.com: new article (live)
- https://probashiinfo.com/spain-minimum-wage-2026/ (post #5691). It covers the Spain SMI for 2026 (€1,221 × 14) and 2027 (€1,286 × 14), with BOE sources, FAQPage + Article schema, and internal links to the Europe, Romania and Bulgaria wage pages and the Madrid embassy page.
- Published by branch `seo/probashi-articles-2026-11-26`, commit 4c921a3, run 47726495380.
- Rollback: move post #5691 to trash.
- Sitemap: post-sitemap1.xml was resubmitted to Google (204). IndexNow for probashiinfo still returns 403 because the key file is not hosted.

### dreamintcs.com: /work-permit/croatia 404 → 308 (live)
- Vercel project `prj_D9jus2C46gD4XICaFdUQCFGhL6RI` (team kasim8). Project routing rule `croatia-404-redirect` (route id 76a7227e-f289-4435-a66d-3c0bb9d9d60c, version 7fdde87a-77c5-412d-b5a5-ca7b3e531874) sends `^/work-permit/croatia/?$` to `/blog/croatia-work-permit-from-bangladesh-r6vz`.
- No redeploy was needed. Tested on the staged alias first, then promoted.
- Rollback: Vercel → Project → Routing rules → disable or delete `croatia-404-redirect`. Remove it once a real /work-permit/croatia page ships.
- Verified: live returns 308 to the target, and the target returns 200. IndexNow 200; sitemap resubmitted.

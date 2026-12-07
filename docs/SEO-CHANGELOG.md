# SEO changelog

Newest first. All times are Europe/Budapest (UTC+1). Each entry lists what changed, why, the URLs, how to roll back, and how it was verified.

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

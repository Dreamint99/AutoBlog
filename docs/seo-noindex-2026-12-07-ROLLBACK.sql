-- Re-index everything noindexed on 7 Dec 2026 (pages are read from seo_pruning, cached up to 1 h + edge 30 min)
DELETE FROM seo_pruning WHERE reason='thin-or-mock-2026-12-07';

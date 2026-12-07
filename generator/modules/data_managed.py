"""Pages whose facts are maintained by a data job, not by the LLM (added 7 Dec 2026).

drip.py's dedupe-refresh and content_update.py's stale refresh must NOT rewrite these, or the live
Forbes figures written by forbes_refresh.py would be replaced with model-written (stale) numbers.
"""
import re

_COUNTLY = re.compile(r"^(?:top-\d+-richest-people-in-.+-2026|richest-people-in-.+-2026-(?:billionaires-net-worth|top-10-billionaires-net-worth)"
                      r"|richest-people-in-the-world-2026-net-worth-rankings-trends)$")


def is_data_managed(site_id: str, slug: str) -> bool:
    return site_id == "countly" and bool(_COUNTLY.match(slug or ""))

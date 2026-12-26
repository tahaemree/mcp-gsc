"""Deterministic, descriptive heuristics over matched final web search rows."""

from collections import defaultdict
from heapq import nsmallest


def query_pages(rows):
    groups = defaultdict(dict)
    for row in rows:
        query, page = row["keys"]
        if row["impressions"] > 0:
            groups[query][page] = row
    return groups


def overlaps(previous, current, limit):
    old = query_pages(previous)
    new = query_pages(current)
    found = []

    def leaders(group):
        return nsmallest(
            2,
            group,
            key=lambda url: (-group[url]["clicks"], -group[url]["impressions"], url),
        )

    for query, group in new.items():
        if len(group) < 2:
            continue
        pages = leaders(group)
        a, b = (group[url] for url in pages)
        if min(a["impressions"], b["impressions"]) < 20:
            continue
        prior = old.get(query, {})
        leader = leaders(prior)[0] if prior else None
        switched = None
        if all(p in prior for p in pages) and leader in pages:
            switched = (
                leader != pages[0]
                if a["clicks"] != b["clicks"]
                and prior[pages[0]]["clicks"] != prior[pages[1]]["clicks"]
                else None
            )
        found.append(
            {
                "query": query,
                "pages": pages,
                "previous_leader": leader,
                "leader_changed": switched,
                "clicks": [a["clicks"], b["clicks"]],
                "impressions": [a["impressions"], b["impressions"]],
                "page_count": len(group),
            }
        )
    return nsmallest(
        limit,
        found,
        key=lambda x: (
            x["leader_changed"] is not True,
            -min(x["impressions"]),
            x["query"],
        ),
    )


def quick_wins(rows, limit):
    # Benchmark against other results in this property's observed position band.
    bands = defaultdict(list)
    for row in rows:
        position = row.get("position")
        if position and 3 <= position <= 20 and row["impressions"] >= 100:
            bands[next(k for k in (5, 10, 15, 20) if position <= k)].append(row)
    found = []
    for band, group in bands.items():
        if len(group) < 4:
            continue
        clicks = sum(r["clicks"] for r in group)
        impressions = sum(r["impressions"] for r in group)
        for r in group:
            other_ctr = (clicks - r["clicks"]) / (impressions - r["impressions"])
            gap = other_ctr * r["impressions"] - r["clicks"]
            if gap >= 1:
                query, page = r["keys"]
                found.append(
                    {
                        "page": page,
                        "query": query,
                        "impressions": r["impressions"],
                        "position": round(r["position"], 2),
                        "ctr": round(r["clicks"] / r["impressions"], 5),
                        "peer_ctr": round(other_ctr, 5),
                        "peer_count": len(group) - 1,
                        "band_end": band,
                        "illustrative_gap_clicks": round(gap, 1),
                    }
                )
    return nsmallest(
        limit,
        found,
        key=lambda x: (-x["illustrative_gap_clicks"], x["page"], x["query"]),
    )


def decay(windows, limit):
    maps = [{r["keys"][0]: r for r in rows} for rows in windows]
    found = []
    for page in set.intersection(*(set(w) for w in maps)):
        rows = [m[page] for m in maps]
        a, b, c = [r["clicks"] for r in rows]
        if a > b > c and a >= 20 and c <= a * 0.8:
            found.append(
                {
                    "page": page,
                    "clicks": [a, b, c],
                    "lost_clicks": a - c,
                    "change_pct": round(100 * (c / a - 1), 1),
                    "impressions": [r["impressions"] for r in rows],
                    "positions": [r.get("position") for r in rows],
                }
            )
    return nsmallest(limit, found, key=lambda x: (-x["lost_clicks"], x["page"]))


def links(rows, target, excluded, limit):
    scores = defaultdict(list)
    for query, group in query_pages(rows).items():
        if target not in group:
            continue
        for url, row in group.items():
            if url == target or url in excluded:
                continue
            scores[url].append(
                (min(group[target]["impressions"], row["impressions"]), query)
            )
    found = []
    for url, pairs in scores.items():
        if len(pairs) < 2:
            continue
        found.append(
            {
                "source": url,
                "target": target,
                "shared_query_count": len(pairs),
                "sample_queries": [q for _, q in sorted(pairs, reverse=True)[:3]],
                "overlap_weight": sum(w for w, _ in pairs),
            }
        )
    return nsmallest(
        limit,
        found,
        key=lambda x: (-x["shared_query_count"], -x["overlap_weight"], x["source"]),
    )

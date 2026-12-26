"""Print a deterministic sample report. No account, network or stored token required."""

import asyncio
import json
import tempfile
import os
from unittest.mock import patch

import gsc_server as server

SITE = "sc-domain:example.com"
PAGE = "https://example.com/guides/coffee/"


class Sample:
    def searchanalytics(self):
        return self

    def query(self, siteUrl, body):
        assert siteUrl == SITE and body["dataState"] == "final"
        period = ["2026-04-06", "2026-05-04", "2026-06-01"].index(body["startDate"])
        dims = body.get("dimensions")
        if body.get("dimensionFilterGroups"):
            clicks = [190, 150, 95][period]
            keys = {"device": ["MOBILE"], "query": ["coffee guide"]}
            return {
                "rows": [
                    {
                        "clicks": clicks,
                        "impressions": 2000,
                        **({"keys": keys[dims[0]]} if dims else {}),
                    }
                ]
            }
        if dims == ["page"]:
            return {
                "rows": [
                    {
                        "keys": [PAGE],
                        "clicks": [190, 150, 95][period],
                        "impressions": 2000,
                        "position": [4, 5, 8][period],
                    }
                ]
            }
        if dims == ["query", "page"]:
            return {
                "rows": [
                    {
                        "keys": ["coffee guide", PAGE],
                        "clicks": [120, 100, 70][period],
                        "impressions": 1000,
                        "position": [4, 5, 8][period],
                    }
                ]
            }
        return {"rows": [{"clicks": [1600, 1500, 1400][period], "impressions": 25000}]}


async def demo():
    async def fixture(request):
        return request

    with (
        tempfile.TemporaryDirectory() as folder,
        patch.dict(os.environ, {"GSC_EXPERIMENTS_DIR": folder}),
        patch.object(server, "ALLOWED_SITES", {SITE}),
        patch.object(server, "get_gsc_service", return_value=Sample()),
        patch.object(server, "_execute", side_effect=fixture),
        patch.object(server, "_settled_through", return_value="2026-06-28"),
    ):
        report = await server.seo_health_report(SITE)
        if (
            not isinstance(report, dict)
            or report.get("click_delta") != -100
            or len(report.get("tasks", [])) != 1
        ):
            raise RuntimeError("Unexpected demo result")
        history = server.experiments
        history.save("coffee", SITE, PAGE, "2026-04-01", "template", "traffic")
        history.snapshot(
            history.load("coffee", SITE),
            28,
            {"status": "complete", "after_minus_before": {"clicks": -12}},
        )
        preview = await server.preview_seo_change(
            SITE,
            PAGE,
            "template",
            ["src/guides/layout.tsx"],
            12,
            "<title>Coffee</title><h1>Coffee</h1>",
        )
        if (
            "review_prior_declines" not in preview["checks"]
            or preview["risk"] != "high"
        ):
            raise RuntimeError("Missing preview checks")
        print(
            json.dumps(
                {
                    "source": "fictional_offline_fixture",
                    "report": report,
                    "preview": preview,
                },
                indent=2,
            )
        )


if __name__ == "__main__":
    asyncio.run(demo())

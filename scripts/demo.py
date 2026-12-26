"""Print a deterministic sample report. No account, network or stored token required."""

import asyncio
import json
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
        print(
            json.dumps(
                {"source": "fictional_offline_fixture", "report": report}, indent=2
            )
        )


if __name__ == "__main__":
    asyncio.run(demo())

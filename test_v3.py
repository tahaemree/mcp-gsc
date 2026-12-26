import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch, AsyncMock
from test_agent import SITE, PAGE, FRESH
from test_gsc_server import _load_module, _routed_service
from test_workflow import workload
from test_opportunities import row
import gsc_verify as verify
import gsc_opportunities as opps


class Regression(unittest.IsolatedAsyncioTestCase):
    def test_html_losses(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "index.html"
            file.write_text(
                '<h1>A</h1><h1>B</h1><meta name="robots" content="noindex"><script type="application/ld+json">{"@type":"Product"}</script>'
            )
            old = verify.scan(file.parent, PAGE)
            file.write_text("")
            diff = verify.compare(old, verify.scan(file.parent, PAGE))
            self.assertEqual(
                {r["code"] for r in diff["regressions"]},
                {"h1_missing", "noindex_removed", "schema_types_removed"},
            )

    async def test_quota_not_verdict(self):
        m = _load_module()
        with (
            patch.object(
                m,
                "get_gsc_service",
                return_value=_routed_service(
                    lambda b: {} if b.get("dimensions") == ["query"] else workload(b),
                    FRESH,
                ),
            ),
            patch.object(
                m,
                "_inspect_single_url",
                new_callable=AsyncMock,
                return_value={"error": "429"},
            ),
        ):
            self.assertEqual(
                (await m.seo_health_report(SITE, inspect_top=1))["tasks"][0]["action"],
                "inspection_failed",
            )
            self.assertIn(
                "inspection_failed",
                (await m.plan_page_fix(SITE, PAGE, include_inspection=True))[
                    "evidence_limits"
                ],
            )

    def test_backlog(self):
        self.assertEqual(
            opps.backlog(
                [[], [row("a", 1), row("b", 1000)], [row("b", 1)]], [[], []], 1, False
            )[0]["page"],
            "b",
        )

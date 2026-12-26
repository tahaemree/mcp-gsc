import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import gsc_verify
from test_agent import SITE, PAGE, FRESH
from test_gsc_server import _load_module, _routed_service


class Diagnosis(unittest.IsolatedAsyncioTestCase):
    async def test_optional_diagnostics(self):
        m = _load_module()
        with patch.object(m, "get_gsc_service") as service:
            self.assertEqual((await m.doctor())["google"], "unchecked")
            service.assert_not_called()

        def route(body):
            old = body["startDate"] == "2026-05-04"
            if not body.get("dimensions"):
                return {"rows": [{"clicks": 100 if old else 200}]}
            self.assertEqual(body["rowLimit"], 25000)
            return {
                "rows": [
                    {"keys": ["query"], "clicks": 30 if old else 10, "impressions": 200}
                ]
            }

        with (
            patch.object(
                m, "get_gsc_service", return_value=_routed_service(route, FRESH)
            ),
            patch.object(
                m, "_inspect_single_url", return_value={"index_verdict": "FAIL"}
            ),
        ):
            r = await m.plan_page_fix(SITE, PAGE, True, True)
            self.assertEqual(r["confidence"], "low")
            self.assertIn("no_net_click_loss", r["evidence_limits"])
            self.assertIn("verify_indexing", r["evidence_limits"])
            self.assertFalse(r["ready_for_edit"])

    async def test_baseline(self):
        m = _load_module()

        def route(body):
            old = body["startDate"] == "2026-06-14"
            return {
                "rows": [
                    {
                        "clicks": 100
                        if old
                        else (95 if "dimensionFilterGroups" in body else 80)
                    }
                ]
            }

        with patch.object(
            m, "get_gsc_service", return_value=_routed_service(route, FRESH)
        ):
            result = await m.measure_page_change(SITE, PAGE, "2026-06-21", 7)
        self.assertEqual(result["page_minus_baseline_pp"], 15)

    async def test_parser_and_verify(self):
        m = _load_module()
        html = '<template><meta name=robots content=noindex></template><svg><title>Ignore</title></svg><script type="application/ld+json; charset=utf-8">{</script><title>Check</title>'
        result = await m.audit_page_html(SITE, PAGE, html, True)
        self.assertEqual(result["metadata"]["titles"], ["Check"])
        self.assertFalse(result["metadata"]["robots"])
        self.assertEqual(result["counts"]["invalid_json_ld"], 1)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)

            def snapshot(href):
                (path / "about.html").write_text(f'<link rel=canonical href="{href}">')
                return gsc_verify.scan(path, "https://example.com/", "strip-html")

            self.assertNotIn("canonical_differs", snapshot("/about")["about.html"])
            report = gsc_verify.compare(snapshot("/a"), snapshot("/b"))
            self.assertEqual(
                report["regressions"][0]["code"], "resolved_canonical_changed"
            )

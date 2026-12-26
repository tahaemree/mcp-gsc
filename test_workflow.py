import os
import tempfile
import unittest
from unittest.mock import patch
import gsc_experiments as exp
from test_agent import SITE, PAGE, FRESH
from test_gsc_server import _load_module, _routed_service
from test_opportunities import row


def workload(body):
    if body.get("dimensions") == ["query", "page"]:
        return {"rows": [row(PAGE, 20, "q")]}
    if body.get("dimensions") == ["page"]:
        return {
            "rows": [
                row(
                    PAGE,
                    {"2026-04-06": 50, "2026-05-04": 40, "2026-06-01": 25}[
                        body["startDate"]
                    ],
                )
            ]
        }
    return {"rows": [{"clicks": 42, "impressions": 200}]}


class Project(unittest.IsolatedAsyncioTestCase):
    async def test_backlog(self):
        mod = _load_module()
        api = _routed_service(workload, FRESH)
        with patch.object(mod, "get_gsc_service", return_value=api):
            report = await mod.generate_seo_backlog(SITE)
        self.assertEqual(len(report["tasks"]), 1)
        self.assertEqual(
            {r["kind"] for r in report["tasks"][0]["signals"]}, {"click_loss", "decay"}
        )
        self.assertEqual(api.searchanalytics().query.call_count, 6)

    async def test_record(self):
        mod = _load_module()
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.dict(os.environ, {"GSC_EXPERIMENTS_DIR": tmp}),
        ):
            exp.save("test", SITE, PAGE, "2026-06-01")
            with self.assertRaises(FileExistsError):
                exp.save("test", SITE, PAGE, "2026-06-01")
            for bad in ["../other", "bad/path", ""]:
                with self.assertRaises(ValueError):
                    exp.load(bad, SITE)
            with self.assertRaises(ValueError):
                exp.load("test", "sc-domain:other.com")
            with self.assertRaises(ValueError):
                exp.save("bad", SITE, PAGE + "?s=secret", "2026-06-01")
            with patch.object(
                mod, "get_gsc_service", return_value=_routed_service(workload, FRESH)
            ):
                report = await mod.track_seo_experiment(SITE, "test", 7)
                self.assertEqual(report["measurement"]["status"], "complete")

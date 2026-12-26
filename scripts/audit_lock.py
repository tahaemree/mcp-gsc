"""Check all pinned runtime packages, including platform-specific ones, against OSV."""

import json
import sys
import tomllib
from pathlib import Path
from urllib.request import Request, urlopen

lock = tomllib.loads(
    (Path(__file__).resolve().parents[1] / "uv.lock").read_text("utf-8")
)
queries = []
for p in lock["package"]:
    if p["source"] == {"editable": "."}:
        continue
    if p["source"] != {"registry": "https://pypi.org/simple"}:
        sys.exit("Unexpected dependency source")
    queries.append(
        {"package": {"name": p["name"], "ecosystem": "PyPI"}, "version": p["version"]}
    )
request = Request(
    "https://api.osv.dev/v1/querybatch",
    data=json.dumps({"queries": queries}).encode(),
    headers={"Content-Type": "application/json"},
)
with urlopen(request, timeout=45) as response:
    results = json.load(response)["results"]
if not queries or len(queries) != len(results):
    sys.exit("Incomplete OSV response")
affected = 0
for query, result in zip(queries, results, strict=True):
    if result.get("vulns"):
        affected += 1
        print(
            query["package"]["name"],
            query["version"],
            *(item["id"] for item in result["vulns"]),
        )
print(f"{len(queries)} locked packages checked. {affected} affected.")
sys.exit(int(affected > 0))

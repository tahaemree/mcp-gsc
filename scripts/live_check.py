"""Opt-in, read-only check. Never print property names, credentials or API errors."""

import asyncio
import json
import gsc_server


async def main():
    result = await gsc_server.list_properties()
    if not isinstance(result, str) or not result.startswith("{"):
        raise SystemExit(
            "No permitted properties found. Check authentication and GSC_ALLOWED_SITES."
        )
    properties = json.loads(result)["properties"]
    assert all(p["site_url"] in gsc_server.ALLOWED_SITES for p in properties)
    print(f"{len(properties)} permitted properties visible.")


if __name__ == "__main__":
    asyncio.run(main())

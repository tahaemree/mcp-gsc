"""Exercise the installed package via stdio, with no Google identity."""

import asyncio
import json
import sys
import tempfile
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def check():
    with tempfile.TemporaryDirectory() as folder:
        params = StdioServerParameters(
            command=sys.executable,
            args=["-I", "-m", "gsc_server"],
            cwd=folder,
            env={
                "GSC_ALLOWED_SITES": "",
                "GSC_PROFILE": "",
                "GSC_CREDENTIALS_PATH": "",
            },
        )
        async with stdio_client(params) as streams, ClientSession(*streams) as client:
            await client.initialize()
            tools = (await client.list_tools()).tools
            assert all(t.annotations.readOnlyHint for t in tools)
            caps = await client.call_tool("get_capabilities", {})
            assert json.loads(caps.content[0].text)["allowed_property_count"] == 0
            for name, args in [
                ("list_properties", {}),
                ("prioritize_pages", {"site_url": "sc-domain:invalid.example"}),
            ]:
                result = await client.call_tool(name, args)
                assert result.isError and "GSC_ALLOWED_SITES" in result.content[0].text
            print(f"{len(tools)} read-only tools. Unconfigured access denied.")


if __name__ == "__main__":
    asyncio.run(check())

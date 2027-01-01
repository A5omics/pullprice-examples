"""Exercise the no-key PullPrice MCP server over stdio using the Python SDK."""
import asyncio
from importlib.metadata import version
import json
from pathlib import Path
import platform
import shutil
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def verify():
    node = shutil.which("node")
    if not node:
        raise RuntimeError("Install Node.js 22.12 or newer first.")
    server = Path(__file__).resolve().with_name("public-server.mjs")
    params = StdioServerParameters(
        command=node, args=[str(server)],
        env={"PATH": str(Path(sys.executable).parent), "PULLPRICE_SYNTHETIC_CHECK": "1"},
    )
    calls = [
        ("matchJapanesePokemonIds", {"market": "cardmarket", "ids": [557270]}, [573596]),
        ("matchFabMarvelPair", {"value": "MST001"}, [551458, 543928]),
        ("lookupPublicCards", {"edition": "auto", "values": ["517045", "630870", "551458", "516654"]},
         [517045, 630870, 551458, 516654]),
    ]
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(reader, writer) as client:
            info = (await client.initialize()).serverInfo
            if info.name != "pullprice-public":
                raise RuntimeError("Unexpected server.")
            tools = {tool.name for tool in (await client.list_tools()).tools}
            checked = {}
            for name, arguments, expected in calls:
                if name not in tools:
                    raise RuntimeError(f"Missing tool {name}")
                result = await client.call_tool(name, arguments)
                if result.isError or not result.structuredContent:
                    raise RuntimeError(f"{name} failed. Check the server and network.")
                rows = result.structuredContent["products"]
                ids = [row["tcgplayerProductId"] for row in rows]
                if ids != expected:
                    raise RuntimeError(f"Review the product identities for {name}")
                checked[name] = ids
            return {"client": version("mcp"), "python": platform.python_version(),
                    "server": info.version, "tools": len(tools), "checked": checked}


if __name__ == "__main__":
    print(json.dumps(asyncio.run(asyncio.wait_for(verify(), 90)), indent=2))

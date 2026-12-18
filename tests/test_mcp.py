import os
from pathlib import Path
import sys
import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("mcp"), "Optional MCP SDK missing")
class ServerTests(unittest.IsolatedAsyncioTestCase):
    async def test_stdio(self):
        import asyncio
        asyncio.get_running_loop().slow_callback_duration = 15
        from mcp import Client, StdioServerParameters
        root = Path(__file__).resolve().parents[1]
        params = StdioServerParameters(command=sys.executable, args=[
            "-m", "project_mapper", "serve", str(root / "examples/shop")],
            cwd=str(root), env={"PYTHONPATH": os.environ.get("PYTHONPATH", "")})
        async with Client(params, read_timeout_seconds=15) as client:
            async def ask(command, query=""):
                result = await client.call_tool("navigate", {"command": command, "query": query})
                return result.structured_content
            self.assertEqual((await ask("summary"))["rows"][0]["files"], 3)
            self.assertIn("round", (await ask("read", "pricing.py:total"))["rows"][0]["source"])
            for action in ("diff", "remember", "recall", "forget", "batch"):
                self.assertEqual((await ask(action))["error"], "unsupported_command")
            self.assertEqual((await ask("read", "../private.py:x"))["error"], "symbol_not_found")

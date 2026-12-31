import asyncio
import json
import sys
import unittest
from pathlib import Path

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


ROOT = Path(__file__).resolve().parents[2]
SERVER = ROOT / "scripts" / "legal_sources_mcp.py"


class LocalMcpTests(unittest.TestCase):
    def test_stdio_server_registers_expected_tools_and_lists_sources(self):
        async def verify_server():
            parameters = StdioServerParameters(
                command=sys.executable,
                args=[str(SERVER)],
                cwd=ROOT,
                env={
                    "PYTHONUTF8": "1",
                    "PYTHONDONTWRITEBYTECODE": "1",
                },
            )
            async with stdio_client(parameters) as (read_stream, write_stream):
                async with ClientSession(read_stream, write_stream) as client:
                    await client.initialize()
                    listed_tools = await client.list_tools()
                    tool_names = {tool.name for tool in listed_tools.tools}
                    self.assertTrue(
                        {
                            "list_registered_sources",
                            "check_registered_source",
                            "refresh_pdf_candidates",
                            "read_retrieval_results",
                            "get_code_upload_location",
                            "stage_repository_snapshot",
                            "run_sandbox_command",
                        }.issubset(tool_names)
                    )

                    result = await client.call_tool("list_registered_sources", {})
                    payload = json.loads(result.content[0].text)
                    self.assertGreaterEqual(len(payload["sources"]), 10)
                    self.assertTrue(
                        all(
                            source["review_status"] == "pending"
                            for source in payload["sources"]
                        )
                    )

        asyncio.run(verify_server())


if __name__ == "__main__":
    unittest.main()

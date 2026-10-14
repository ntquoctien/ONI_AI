import asyncio
import json
import os

import httpx2
import pytest

from agent.config import ROOT, Settings
from agent.oni_client import OniClient

pytestmark = [pytest.mark.live, pytest.mark.skipif(os.getenv("RUN_ONI_INTEGRATION") != "1",
                                                  reason="Set RUN_ONI_INTEGRATION=1 for read-only ONI checks")]
EXPECTED_TOOLS = {"building_control", "navigation_control", "game_control", "orders_control",
                  "benchmark", "server_control", "world_editor"}


def test_live_sdk_state():
    async def check():
        async with asyncio.timeout(60):
            async with OniClient.connect(Settings.from_env()) as client:
                assert client.info.server_info.name == "OniMcp"
                assert client.info.protocol_version == "2025-11-25"
                assert EXPECTED_TOOLS <= client.tools.keys()
                assert "oni://colony/status" in {str(resource.uri) for resource in client.resources}
                state = await client.read_state()
                assert state.save_name
                manifest = await client.read_json("oni://tools/manifest")
                assert manifest["toolCount"] >= len(EXPECTED_TOOLS)
    asyncio.run(check())


@pytest.mark.parametrize("version", ["2025-06-18", "2025-11-25", "2026-07-28"])
def test_live_protocol_matrix(version):
    settings = Settings.from_env()
    headers = {"Accept": "application/json, text/event-stream", "Mcp-Protocol-Version": version}
    with httpx2.Client(timeout=15, trust_env=False) as http:
        if version.startswith("2025"):
            response = http.post(settings.mcp_url, headers=headers, json={
                "jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
                    "protocolVersion": version, "capabilities": {},
                    "clientInfo": {"name": "oni-ai-readonly-test", "version": "1.0"}}})
            response.raise_for_status()
            body = response.json()
            assert "error" not in body, body
            assert body["result"]["protocolVersion"] == version
            headers["Mcp-Session-Id"] = response.headers["Mcp-Session-Id"]
            try:
                response = http.post(settings.mcp_url, headers=headers, json={
                    "jsonrpc": "2.0", "method": "notifications/initialized"})
                response.raise_for_status()
                response = http.post(settings.mcp_url, headers=headers, json={
                    "jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
                response.raise_for_status()
                body = response.json()
                assert "error" not in body, body
                assert EXPECTED_TOOLS <= {tool["name"] for tool in body["result"]["tools"]}
            finally:
                http.delete(settings.mcp_url, headers=headers).raise_for_status()
        else:
            headers["Mcp-Method"] = "tools/list"
            response = http.post(settings.mcp_url, headers=headers, json={
                "jsonrpc": "2.0", "id": 3, "method": "tools/list", "params": {"_meta": {
                    "io.modelcontextprotocol/protocolVersion": version,
                    "io.modelcontextprotocol/clientCapabilities": {}}}})
            response.raise_for_status()
            body = response.json()
            assert "error" not in body, body
            assert {tool["name"] for tool in body["result"]["tools"]} == {"benchmark"}
            assert "Mcp-Session-Id" not in response.headers
        (ROOT / "logs").mkdir(exist_ok=True)
        (ROOT / f"logs/protocol-{version}.json").write_text(json.dumps(body, indent=2), encoding="utf-8")

import asyncio
import json
import sys
import traceback

from mcp.shared.exceptions import MCPError

from agent.config import ROOT, Settings
from agent.oni_client import GameNotInitialized, OniClient


async def main():
    settings = Settings.from_env()
    (ROOT / "logs").mkdir(exist_ok=True)
    try:
        async with asyncio.timeout(90):
            async with OniClient.connect(settings) as client:
                info = client.info
                print("Connected to OniMcp")
                print("Server:", info.server_info.name)
                print("Version:", info.server_info.version)
                print("Protocol:", info.protocol_version)
                print("\nAvailable MCP tools:")
                for name in client.tools:
                    print("-", name)
                print("\nAvailable resources:")
                for resource in client.resources:
                    print("-", resource.uri)
                result = {"initialize": info.model_dump(mode="json"),
                          "tools": [tool.model_dump(mode="json") for tool in client.tools.values()],
                          "resources": [resource.model_dump(mode="json") for resource in client.resources],
                          "warnings": client.warnings}
                game_state_available = True
                for name, uri in {"manifest": "oni://tools/manifest", "state": "oni://colony/status"}.items():
                    try:
                        result[name] = await client.read_json(uri)
                    except GameNotInitialized as error:
                        game_state_available = False
                        result[name] = {"available": False, "message": str(error)}
                        print(f"\nGame state unavailable: {error}.")
                        print("Load a colony in ONI, keep it paused, then run this check again.")
                    except MCPError as error:
                        if error.code != -32601:
                            raise
                        result["warnings"].append(f"{uri}: resources/read unsupported (-32601)")
                for warning in result["warnings"]:
                    print("Warning:", warning)
                (ROOT / "logs/mcp_probe.json").write_text(
                    json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
                print("\nRead-only evidence: logs/mcp_probe.json")
                return 0 if game_state_available else 2
    except BaseException:
        (ROOT / "logs/mcp_error.txt").write_text(traceback.format_exc(), encoding="utf-8")
        raise


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))

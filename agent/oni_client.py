import json
from contextlib import asynccontextmanager

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from mcp.shared.exceptions import MCPError
from mcp.types import PaginatedRequestParams

SUPPORTED_PROTOCOLS = {"2025-11-25", "2025-06-18"}
READ_RESOURCES = {"oni://colony/status", "oni://tools/manifest", "oni://game/time"}


class GameNotInitialized(RuntimeError):
    pass


async def discover(session, method, field):
    items, cursor, seen = [], None, set()
    for _ in range(100):
        try:
            result = await getattr(session, method)(params=PaginatedRequestParams(cursor=cursor))
        except MCPError as error:
            if error.code == -32601:
                return items, f"{method}: unsupported (-32601)"
            raise
        items.extend(getattr(result, field))
        cursor = result.next_cursor
        if not cursor:
            return items, None
        if cursor in seen:
            raise RuntimeError(f"Repeated discovery cursor in {method}")
        seen.add(cursor)
    raise RuntimeError(f"Discovery page limit exceeded: {method}")


class OniClient:
    def __init__(self, session, info):
        self.session = session
        self.info = info
        self.tools = {}
        self.resources = []
        self.warnings = []

    @classmethod
    @asynccontextmanager
    async def connect(cls, settings):
        async with streamable_http_client(settings.mcp_url) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream,
                                     read_timeout_seconds=settings.timeout_seconds) as session:
                info = await session.initialize()
                if info.protocol_version not in SUPPORTED_PROTOCOLS:
                    raise RuntimeError(f"Full tool access requires a 2025 session; got {info.protocol_version}")
                client = cls(session, info)
                tools, warning = await discover(session, "list_tools", "tools")
                client.tools = {tool.name: tool for tool in tools}
                if warning:
                    client.warnings.append(warning)
                client.resources, warning = await discover(session, "list_resources", "resources")
                if warning:
                    client.warnings.append(warning)
                if set(client.tools) == {"benchmark"}:
                    client.warnings.append("Only benchmark exposed; full tools unavailable on this server/session")
                yield client

    async def read_json(self, uri):
        if uri not in READ_RESOURCES:
            raise ValueError("Resource outside the reviewed read-only allowlist")
        result = await self.session.read_resource(uri)
        if len(result.contents) != 1 or not hasattr(result.contents[0], "text"):
            raise ValueError(f"Expected one JSON text resource: {uri}")
        data = json.loads(result.contents[0].text)
        if isinstance(data, dict) and (data.get("message") == "Game not initialized"
                                      or data.get("error") == "Game not initialized"):
            raise GameNotInitialized("ONI is running, but no colony is loaded yet")
        if not isinstance(data, dict) or data.get("error") or data.get("success") is False:
            raise ValueError(f"Resource failed: {uri}: {data}")
        return data

    async def read_state(self):
        from agent.safety import GameState
        return GameState.model_validate(await self.read_json("oni://colony/status"))

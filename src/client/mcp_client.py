
import json
import sys
from contextlib import AsyncExitStack
from datetime import timedelta
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


PROJECT_ROOT = Path(__file__).resolve().parents[2]

SESSION_TIMEOUT_SECONDS = 15
TOOL_TIMEOUT_SECONDS = 60


class MCPHostClient:
    """Manage communication with the enterprise MCP server."""

    def __init__(self) -> None:
        self.session: ClientSession | None = None
        self.exit_stack = AsyncExitStack()

    async def connect(self) -> None:
        """Launch the MCP server and initialize a session."""

        server_params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "src.server.mcp_server"],
            cwd=str(PROJECT_ROOT),
        )

        try:
            transport = await self.exit_stack.enter_async_context(
                stdio_client(server_params)
            )

            read_stream, write_stream = transport

            self.session = await self.exit_stack.enter_async_context(
                ClientSession(
                    read_stream,
                    write_stream,
                    read_timeout_seconds=timedelta(
                        seconds=SESSION_TIMEOUT_SECONDS
                    ),
                )
            )

            await self.session.initialize()

        except BaseException:
            await self.close()
            raise

    async def discover_tools(self) -> list[dict[str, Any]]:
        """Discover MCP tools and convert them to OpenAI schemas."""

        if self.session is None:
            raise RuntimeError("MCP client is not connected.")

        response = await self.session.list_tools()

        return [
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description or "",
                    "parameters": tool.inputSchema,
                },
            }
            for tool in response.tools
        ]

    async def call_tool(
        self,
        name: str,
        arguments: dict[str, Any],
    ) -> str:
        """Execute a tool through MCP with bounded execution."""

        if self.session is None:
            raise RuntimeError("MCP client is not connected.")

        try:
            result = await self.session.call_tool(
                name,
                arguments=arguments,
                read_timeout_seconds=timedelta(
                    seconds=TOOL_TIMEOUT_SECONDS
                ),
            )

            if result.isError:
                return json.dumps({
                    "success": False,
                    "error": "MCP tool execution failed.",
                })

            text_parts = [
                content.text
                for content in result.content
                if content.type == "text"
            ]

            response = "\n".join(text_parts)

            if not response.strip():
                return json.dumps({
                    "success": False,
                    "error": "MCP tool returned an empty response.",
                })

            return response

        except Exception:
            return json.dumps({
                "success": False,
                "error": "MCP tool request failed or timed out.",
            })

    async def close(self) -> None:
        """Close the MCP session and server process."""

        try:
            await self.exit_stack.aclose()
        finally:
            self.session = None

    async def __aenter__(self):
        await self.connect()
        return self

    async def __aexit__(
        self,
        exc_type,
        exc_value,
        traceback,
    ):
        await self.close()

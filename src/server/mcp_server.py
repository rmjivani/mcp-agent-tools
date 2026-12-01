from mcp.server.fastmcp import FastMCP

from src.server.tools.sql_tool import query_database
from src.server.tools.weather_tool import get_current_weather
from src.server.tools.math_tool import calculate_expression


# Initialize the MCP server
mcp = FastMCP("enterprise-operations")


# Register the three enterprise tools
mcp.tool()(query_database)
mcp.tool()(get_current_weather)
mcp.tool()(calculate_expression)


def main() -> None:
    """Start the MCP server using stdio transport."""

    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
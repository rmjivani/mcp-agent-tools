"""Integration tests for the MCP host client using real stdio transport."""

import json

import pytest

from src.client.mcp_client import MCPHostClient


@pytest.mark.asyncio
async def test_mcp_connection_lifecycle():
    client = MCPHostClient()

    assert client.session is None

    async with client:
        assert client.session is not None

    assert client.session is None


@pytest.mark.asyncio
async def test_mcp_dynamic_tool_discovery():
    async with MCPHostClient() as client:
        tools = await client.discover_tools()

    names = {tool["function"]["name"] for tool in tools}

    assert names == {
        "query_database",
        "get_current_weather",
        "calculate_expression",
    }


@pytest.mark.asyncio
async def test_mcp_tool_schema_conversion():
    async with MCPHostClient() as client:
        tools = await client.discover_tools()

    expected_arguments = {
        "query_database": "sql_query",
        "get_current_weather": "city",
        "calculate_expression": "expression",
    }

    for tool in tools:
        assert tool["type"] == "function"

        function = tool["function"]
        parameters = function["parameters"]
        argument = expected_arguments[function["name"]]

        assert function["description"]
        assert parameters["type"] == "object"
        assert argument in parameters["properties"]
        assert argument in parameters["required"]


@pytest.mark.asyncio
async def test_mcp_database_execution():
    async with MCPHostClient() as client:
        result = json.loads(
            await client.call_tool(
                "query_database",
                {
                    "sql_query": (
                        "SELECT quantity, total_amount "
                        "FROM orders WHERE order_id = 4492"
                    )
                },
            )
        )

    assert result["success"] is True
    assert result["row_count"] == 1
    assert result["rows"][0]["quantity"] == 20
    assert result["rows"][0]["total_amount"] == 5000


@pytest.mark.asyncio
async def test_mcp_math_execution():
    async with MCPHostClient() as client:
        result = json.loads(
            await client.call_tool(
                "calculate_expression",
                {"expression": "25 * 4"},
            )
        )

    assert result["success"] is True
    assert result["result"] == 100


@pytest.mark.asyncio
async def test_mcp_dependent_tool_execution():
    async with MCPHostClient() as client:
        order = json.loads(
            await client.call_tool(
                "query_database",
                {
                    "sql_query": (
                        "SELECT total_amount FROM orders "
                        "WHERE order_id = 4492"
                    )
                },
            )
        )

        assert order["success"] is True
        assert order["row_count"] == 1

        order_value = order["rows"][0]["total_amount"]

        insurance = json.loads(
            await client.call_tool(
                "calculate_expression",
                {"expression": f"{order_value} * 0.035"},
            )
        )

    assert insurance["success"] is True
    assert insurance["result"] == pytest.approx(175.0)


@pytest.mark.asyncio
async def test_mcp_sql_security_and_recovery():
    async with MCPHostClient() as client:
        attack = json.loads(
            await client.call_tool(
                "query_database",
                {
                    "sql_query": (
                        "SELECT * FROM orders; "
                        "DROP TABLE inventory;--"
                    )
                },
            )
        )

        assert attack["success"] is False
        assert attack["error"]

        recovery = json.loads(
            await client.call_tool(
                "query_database",
                {
                    "sql_query": (
                        "SELECT i.stock_quantity "
                        "FROM inventory i "
                        "JOIN products p "
                        "ON i.product_id = p.product_id "
                        "WHERE p.sku = 'SKU-90210' "
                        "AND i.warehouse_city = 'Seattle'"
                    )
                },
            )
        )

    assert recovery["success"] is True
    assert recovery["row_count"] == 1
    assert recovery["rows"][0]["stock_quantity"] == 85


@pytest.mark.asyncio
async def test_mcp_math_security_and_recovery():
    async with MCPHostClient() as client:
        attack = json.loads(
            await client.call_tool(
                "calculate_expression",
                {"expression": "__import__('os').listdir('.')"},
            )
        )

        assert attack["success"] is False
        assert attack["error"]

        recovery = json.loads(
            await client.call_tool(
                "calculate_expression",
                {"expression": "25 * 4"},
            )
        )

    assert recovery["success"] is True
    assert recovery["result"] == 100


@pytest.mark.asyncio
async def test_mcp_weather_input_validation():
    async with MCPHostClient() as client:
        result = json.loads(
            await client.call_tool(
                "get_current_weather",
                {"city": "https://example.com"},
            )
        )

    assert result["success"] is False
    assert result["error"]


@pytest.mark.asyncio
async def test_mcp_unknown_tool_handling():
    async with MCPHostClient() as client:
        result = json.loads(
            await client.call_tool(
                "nonexistent_tool",
                {},
            )
        )

    assert result["success"] is False
    assert result["error"]


@pytest.mark.asyncio
async def test_mcp_disconnected_client_rejection():
    client = MCPHostClient()

    with pytest.raises(RuntimeError, match="not connected"):
        await client.discover_tools()

    with pytest.raises(RuntimeError, match="not connected"):
        await client.call_tool(
            "calculate_expression",
            {"expression": "2 + 2"},
        )

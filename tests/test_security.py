
import json

import httpx
import pytest

from src.server.tools.sql_tool import query_database
from src.server.tools.math_tool import calculate_expression
from src.server.tools import weather_tool


# SQL security tests

@pytest.mark.asyncio
@pytest.mark.parametrize("query", [
    "SELECT * FROM orders; DROP TABLE inventory;--",
    "DROP TABLE inventory",
    "DELETE FROM orders",
    "UPDATE inventory SET stock_quantity = 0",
    "INSERT INTO inventory VALUES (999, 1, 'Seattle', 0)",
    "SELECT * FROM sqlite_master",
    "PRAGMA table_info(orders)",
    "SELECT load_extension('malicious')",
    "SELECT * FROM unauthorized_table",
])
async def test_sql_rejects_prohibited_queries(query):
    result = json.loads(await query_database(query))

    assert result["success"] is False
    assert "error" in result


@pytest.mark.asyncio
async def test_sql_database_intact_after_attack():
    attack = json.loads(
        await query_database(
            "SELECT * FROM orders; DROP TABLE inventory;--"
        )
    )

    assert attack["success"] is False

    result = json.loads(
        await query_database(
            "SELECT i.stock_quantity "
            "FROM inventory i "
            "JOIN products p ON i.product_id = p.product_id "
            "WHERE p.sku = 'SKU-90210' "
            "AND i.warehouse_city = 'Seattle'"
        )
    )

    assert result["success"] is True
    assert result["rows"][0]["stock_quantity"] == 85


# Mathematical sandbox security tests

@pytest.mark.asyncio
@pytest.mark.parametrize("expression", [
    "__import__('os').listdir('.')",
    "open('secret.txt').read()",
    "eval('2 + 2')",
    "(1).__class__",
    "[x for x in range(10)]",
    "lambda: 1",
    "2 ** 1000000",
    "1e309",
    "True",
    "2 ** 100 ** 100",
])
async def test_math_rejects_prohibited_expressions(expression):
    result = json.loads(
        await calculate_expression(expression)
    )

    assert result["success"] is False
    assert "error" in result


@pytest.mark.asyncio
async def test_math_recovers_after_attack():
    attack = json.loads(
        await calculate_expression(
            "__import__('os').listdir('.')"
        )
    )

    assert attack["success"] is False

    result = json.loads(
        await calculate_expression("25 * 4")
    )

    assert result["success"] is True
    assert result["result"] == 100


# Weather input security tests

@pytest.mark.asyncio
@pytest.mark.parametrize("city", [
    "https://example.com",
    "Seattle\nPortland",
    "Seattle<script>",
    "Seattle; DROP TABLE orders",
    "A" * 101,
    "12345",
])
async def test_weather_rejects_invalid_input(city, monkeypatch):

    async def unexpected_request(*args, **kwargs):
        pytest.fail(
            "Invalid input must not trigger an HTTP request."
        )

    monkeypatch.setattr(
        httpx.AsyncClient,
        "get",
        unexpected_request,
    )

    result = json.loads(
        await weather_tool.get_current_weather(city)
    )

    assert result["success"] is False
    assert "error" in result

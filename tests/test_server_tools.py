
import json

import httpx
import pytest

from src.server.tools.sql_tool import query_database
from src.server.tools.math_tool import calculate_expression
from src.server.tools import weather_tool


# SQL functionality tests

@pytest.mark.asyncio
async def test_sql_order_retrieval():
    result = json.loads(
        await query_database(
            "SELECT quantity, total_amount "
            "FROM orders WHERE order_id = 4492"
        )
    )

    assert result["success"] is True
    assert result["row_count"] == 1
    assert result["rows"][0]["quantity"] == 20
    assert result["rows"][0]["total_amount"] == 5000


@pytest.mark.asyncio
async def test_sql_inventory_retrieval():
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
    assert result["row_count"] == 1
    assert result["rows"][0]["stock_quantity"] == 85
    assert result["truncated"] is False


@pytest.mark.asyncio
async def test_sql_empty_result():
    result = json.loads(
        await query_database(
            "SELECT order_id FROM orders WHERE order_id = -1"
        )
    )

    assert result["success"] is True
    assert result["row_count"] == 0
    assert result["rows"] == []


# Mathematical functionality tests

@pytest.mark.asyncio
async def test_math_shipping_insurance():
    result = json.loads(
        await calculate_expression("5000 * 0.035")
    )

    assert result["success"] is True
    assert result["result"] == pytest.approx(175.0)


@pytest.mark.asyncio
async def test_math_operator_precedence():
    result = json.loads(
        await calculate_expression("2 + 3 * 4")
    )

    assert result["success"] is True
    assert result["result"] == 14


@pytest.mark.asyncio
async def test_math_supported_functions():
    result = json.loads(
        await calculate_expression("sqrt(81) + abs(-4)")
    )

    assert result["success"] is True
    assert result["result"] == 13


@pytest.mark.asyncio
async def test_math_division_by_zero():
    result = json.loads(
        await calculate_expression("10 / 0")
    )

    assert result["success"] is False
    assert "error" in result


# Weather functionality tests

@pytest.mark.asyncio
async def test_weather_success(monkeypatch):
    requested_urls = []

    async def mock_get(self, url, **kwargs):
        requested_urls.append(url)

        if url == weather_tool.GEOCODING_URL:
            data = {
                "results": [
                    {
                        "name": "Seattle",
                        "admin1": "Washington",
                        "country": "United States",
                        "latitude": 47.6062,
                        "longitude": -122.3321,
                    }
                ]
            }

        elif url == weather_tool.WEATHER_URL:
            data = {
                "current": {
                    "temperature_2m": 48.5,
                    "weather_code": 3,
                    "precipitation": 0.0,
                    "wind_speed_10m": 5.2,
                    "time": "2026-12-01T15:30:00",
                }
            }

        else:
            pytest.fail(f"Unexpected URL: {url}")

        return httpx.Response(
            200,
            json=data,
            request=httpx.Request("GET", url),
        )

    monkeypatch.setattr(httpx.AsyncClient, "get", mock_get)

    result = json.loads(
        await weather_tool.get_current_weather("Seattle")
    )

    assert result["success"] is True
    assert result["city"] == "Seattle"
    assert result["temperature_f"] == 48.5
    assert result["conditions"] == "Overcast"
    assert result["precipitation_inches"] == 0.0
    assert result["wind_speed_mph"] == 5.2

    assert requested_urls == [
        weather_tool.GEOCODING_URL,
        weather_tool.WEATHER_URL,
    ]


@pytest.mark.asyncio
async def test_weather_invalid_city():
    result = json.loads(
        await weather_tool.get_current_weather("")
    )

    assert result["success"] is False
    assert result["error"] == "Invalid city name length."


@pytest.mark.asyncio
async def test_weather_city_not_found(monkeypatch):
    async def mock_get(self, url, **kwargs):
        return httpx.Response(
            200,
            json={"results": []},
            request=httpx.Request("GET", url),
        )

    monkeypatch.setattr(httpx.AsyncClient, "get", mock_get)

    result = json.loads(
        await weather_tool.get_current_weather("Unknown City")
    )

    assert result["success"] is False
    assert result["error"] == "City not found."


@pytest.mark.asyncio
async def test_weather_timeout_and_retries(monkeypatch):
    attempts = 0

    async def mock_get(self, url, **kwargs):
        nonlocal attempts
        attempts += 1

        raise httpx.ReadTimeout(
            "Simulated API timeout",
            request=httpx.Request("GET", url),
        )

    monkeypatch.setattr(httpx.AsyncClient, "get", mock_get)
    monkeypatch.setattr(
        weather_tool, "RETRY_DELAY_SECONDS", 0
    )

    result = json.loads(
        await weather_tool.get_current_weather("Seattle")
    )

    assert result["success"] is False
    assert result["error"] == "Weather API request timed out."
    assert attempts == weather_tool.MAX_RETRIES + 1

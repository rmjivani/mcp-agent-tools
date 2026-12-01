import json

import httpx


GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"


def describe_weather(code: int) -> str:
    """Convert a WMO weather code into a readable description."""

    descriptions = {
        0: "Clear sky",
        1: "Mainly clear",
        2: "Partly cloudy",
        3: "Overcast",
        45: "Fog",
        48: "Depositing rime fog",
        51: "Light drizzle",
        53: "Moderate drizzle",
        55: "Dense drizzle",
        56: "Light freezing drizzle",
        57: "Dense freezing drizzle",
        61: "Light rain",
        63: "Moderate rain",
        65: "Heavy rain",
        66: "Light freezing rain",
        67: "Heavy freezing rain",
        71: "Light snowfall",
        73: "Moderate snowfall",
        75: "Heavy snowfall",
        77: "Snow grains",
        80: "Light rain showers",
        81: "Moderate rain showers",
        82: "Heavy rain showers",
        85: "Light snow showers",
        86: "Heavy snow showers",
        95: "Thunderstorm",
        96: "Thunderstorm with light hail",
        99: "Thunderstorm with heavy hail",
    }

    return descriptions.get(code, "Unknown conditions")


async def get_current_weather(city: str) -> str:
    """Retrieve current weather conditions for a city.

    Args:
        city: Name of the city, such as Seattle or Portland.

    Returns:
        A JSON string containing current weather data or an error.
    """

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:

            # Convert city name into geographic coordinates.
            geo_response = await client.get(
                GEOCODING_URL,
                params={
                    "name": city,
                    "count": 1,
                    "language": "en",
                    "format": "json",
                },
            )

            geo_response.raise_for_status()
            geo_data = geo_response.json()

            locations = geo_data.get("results", [])

            if not locations:
                return json.dumps({
                    "success": False,
                    "error": "City not found."
                })

            location = locations[0]

            # Retrieve current weather using the coordinates.
            weather_response = await client.get(
                WEATHER_URL,
                params={
                    "latitude": location["latitude"],
                    "longitude": location["longitude"],
                    "current": (
                        "temperature_2m,"
                        "weather_code,"
                        "precipitation,"
                        "wind_speed_10m"
                    ),
                    "temperature_unit": "fahrenheit",
                    "wind_speed_unit": "mph",
                    "precipitation_unit": "inch",
                    "timezone": "auto",
                },
            )

            weather_response.raise_for_status()
            weather_data = weather_response.json()

            current = weather_data["current"]

            return json.dumps({
                "success": True,
                "city": location["name"],
                "region": location.get("admin1", ""),
                "country": location.get("country", ""),
                "temperature_f": current["temperature_2m"],
                "conditions": describe_weather(
                    current["weather_code"]
                ),
                "precipitation_inches": current["precipitation"],
                "wind_speed_mph": current["wind_speed_10m"],
                "observation_time": current["time"],
            })

    except httpx.TimeoutException:
        return json.dumps({
            "success": False,
            "error": "Weather API request timed out."
        })

    except httpx.HTTPError:
        return json.dumps({
            "success": False,
            "error": "Weather service is unavailable."
        })

    except (KeyError, TypeError, ValueError):
        return json.dumps({
            "success": False,
            "error": "Invalid weather API response."
        })
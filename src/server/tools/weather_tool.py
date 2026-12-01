import asyncio
import json
import math
import unicodedata
from datetime import datetime

import httpx


GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

MAX_CITY_LENGTH = 100
MAX_TEXT_LENGTH = 150
REQUEST_TIMEOUT_SECONDS = 10
TOTAL_TIMEOUT_SECONDS = 45
MAX_RETRIES = 2
RETRY_DELAY_SECONDS = 0.5

RETRYABLE_STATUS_CODES = {
    429, 500, 502, 503, 504
}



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


def error_response(message: str) -> str:
    """Return a safe, structured error response."""
    return json.dumps({
        "success": False,
        "error": message,
    })


def normalize_city(city: str) -> str:
    """Validate and normalize an untrusted city name."""
    if not isinstance(city, str):
        raise ValueError("City must be a string.")

    if len(city) > MAX_CITY_LENGTH:
        raise ValueError("City name length limit exceeded.")

    if any(
        unicodedata.category(char).startswith("C")
        for char in city
    ):
        raise ValueError("City contains prohibited characters.")

    city = unicodedata.normalize("NFKC", city)
    city = " ".join(city.split())

    if not city or len(city) > MAX_CITY_LENGTH:
        raise ValueError("Invalid city name length.")

    if not all(
        char.isalnum() or char in " -'’.,"
        or unicodedata.category(char).startswith("M")
        for char in city
    ):
        raise ValueError("City contains prohibited characters.")

    if not any(char.isalpha() for char in city):
        raise ValueError("City must contain letters.")

    return city


def validate_number(
    value,
    minimum: float,
    maximum: float,
) -> float:
    """Validate an external numeric value."""
    if type(value) not in (int, float):
        raise ValueError("Invalid numeric value.")

    if not minimum <= value <= maximum:
        raise ValueError("Numeric value outside permitted range.")

    if not math.isfinite(value):
        raise ValueError("Non-finite numeric value.")

    return float(value)


def sanitize_text(value: str) -> str:
    """Restrict external text to expected display characters."""
    if not isinstance(value, str):
        raise ValueError("Invalid external text.")

    if len(value) > MAX_TEXT_LENGTH:
        raise ValueError("External text length limit exceeded.")

    value = unicodedata.normalize("NFKC", value)

    if len(value) > MAX_TEXT_LENGTH:
        raise ValueError("External text length limit exceeded.")

    if not all(
        char.isalnum() or char in " -'’.,()"
        or unicodedata.category(char).startswith("M")
        for char in value
    ):
        raise ValueError("Invalid external text characters.")

    return " ".join(value.split())


async def request_with_retry(
    client: httpx.AsyncClient,
    url: str,
    params: dict,
) -> dict:
    """Execute a bounded HTTP request with retry handling."""
    for attempt in range(MAX_RETRIES + 1):
        delay = RETRY_DELAY_SECONDS * (2 ** attempt)

        try:
            response = await client.get(url, params=params)

            if (
                response.status_code in RETRYABLE_STATUS_CODES
                and attempt < MAX_RETRIES
            ):
                retry_after = response.headers.get("Retry-After")

                if retry_after is not None:
                    try:
                        requested_delay = float(retry_after)
                    except ValueError:
                        response.raise_for_status()

                    if (
                        not math.isfinite(requested_delay)
                        or not 0 <= requested_delay <= 5
                    ):
                        response.raise_for_status()

                    delay = max(delay, requested_delay)

                await asyncio.sleep(delay)
                continue

            response.raise_for_status()

            data = response.json()

            if not isinstance(data, dict):
                raise ValueError("Invalid API response structure.")

            return data

        except (httpx.TimeoutException, httpx.NetworkError):
            if attempt == MAX_RETRIES:
                raise

            await asyncio.sleep(delay)

    raise RuntimeError("Weather request failed.")


async def get_current_weather(city: str) -> str:
    """Retrieve validated current weather conditions for a city.

    Args:
        city: Name of the city, such as Seattle or Portland.

    Returns:
        A JSON string containing current weather data or an error.
    """
    try:
        city = normalize_city(city)
    except ValueError as exc:
        return error_response(str(exc))

    try:
        async with asyncio.timeout(TOTAL_TIMEOUT_SECONDS):
            async with httpx.AsyncClient(
                timeout=REQUEST_TIMEOUT_SECONDS,
                follow_redirects=False,
            ) as client:

                # Resolve the validated city name.
                geo_data = await request_with_retry(
                    client,
                    GEOCODING_URL,
                    {
                        "name": city,
                        "count": 1,
                        "language": "en",
                        "format": "json",
                    },
                )

                locations = geo_data.get("results", [])

                if not isinstance(locations, list):
                    raise ValueError("Invalid location data.")

                if not locations:
                    return error_response("City not found.")

                location = locations[0]

                if not isinstance(location, dict):
                    raise ValueError("Invalid location structure.")

                # Validate coordinates before the forecast request.
                latitude = validate_number(
                    location["latitude"], -90, 90
                )
                longitude = validate_number(
                    location["longitude"], -180, 180
                )

                city_name = sanitize_text(location["name"])
                region = sanitize_text(location.get("admin1", ""))
                country = sanitize_text(location.get("country", ""))

                if not city_name:
                    raise ValueError("Invalid location name.")

                # Retrieve current weather conditions.
                weather_data = await request_with_retry(
                    client,
                    WEATHER_URL,
                    {
                        "latitude": latitude,
                        "longitude": longitude,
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

                current = weather_data["current"]

                if not isinstance(current, dict):
                    raise ValueError("Invalid weather data.")

                # Validate external numerical values.
                temperature = validate_number(
                    current["temperature_2m"], -150, 160
                )
                precipitation = validate_number(
                    current["precipitation"], 0, 100
                )
                wind_speed = validate_number(
                    current["wind_speed_10m"], 0, 500
                )

                weather_code = current["weather_code"]

                if (
                    type(weather_code) is not int
                    or not 0 <= weather_code <= 99
                ):
                    raise ValueError("Invalid weather code.")

                # Validate and normalize the observation timestamp.
                observation_time = current["time"]

                if (
                    not isinstance(observation_time, str)
                    or len(observation_time) > 40
                ):
                    raise ValueError("Invalid observation time.")

                observation_time = datetime.fromisoformat(
                    observation_time
                ).isoformat()

                return json.dumps({
                    "success": True,
                    "city": city_name,
                    "region": region,
                    "country": country,
                    "temperature_f": temperature,
                    "conditions": describe_weather(weather_code),
                    "precipitation_inches": precipitation,
                    "wind_speed_mph": wind_speed,
                    "observation_time": observation_time,
                }, allow_nan=False)

    except (TimeoutError, httpx.TimeoutException):
        return error_response(
            "Weather API request timed out."
        )

    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 429:
            return error_response(
                "Weather service rate limit exceeded."
            )

        return error_response(
            "Weather service is unavailable."
        )

    except httpx.HTTPError:
        return error_response(
            "Weather service is unavailable."
        )

    except (KeyError, TypeError, ValueError, OverflowError):
        return error_response(
            "Invalid weather API response."
        )


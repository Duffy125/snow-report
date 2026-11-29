"""Fetch snow data from Open-Meteo and shape it for the templates.

The API is always asked for metric values; conversion happens here so the
units are predictable.
"""
import json
import time
from datetime import date
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
PAST_DAYS = 3
FORECAST_DAYS = 7
CACHE_SECONDS = 600

_cache = {}

CONDITIONS = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Rime fog",
    51: "Light drizzle", 53: "Drizzle", 55: "Heavy drizzle",
    56: "Light freezing drizzle", 57: "Freezing drizzle",
    61: "Light rain", 63: "Rain", 65: "Heavy rain",
    66: "Light freezing rain", 67: "Freezing rain",
    71: "Light snow", 73: "Snow", 75: "Heavy snow", 77: "Snow grains",
    80: "Light rain showers", 81: "Rain showers", 82: "Violent rain showers",
    85: "Light snow showers", 86: "Heavy snow showers",
    95: "Thunderstorm", 96: "Thunderstorm with hail",
    97: "Heavy thunderstorm", 99: "Thunderstorm with heavy hail",
}


class WeatherError(Exception):
    """Raised when the weather service can't give us usable data."""


def _get_json(url, params):
    full_url = f"{url}?{urlencode(params)}"
    cached = _cache.get(full_url)
    if cached and time.time() - cached[0] < CACHE_SECONDS:
        return cached[1]
    try:
        with urlopen(full_url, timeout=10) as response:
            data = json.load(response)
    except (URLError, TimeoutError, OSError, ValueError) as exc:
        raise WeatherError("Couldn't reach the weather service. Try again shortly.") from exc
    if len(_cache) >= 500:  # keep memory bounded
        _cache.clear()
    _cache[full_url] = (time.time(), data)
    return data


def find_places(query):
    """Look up towns and mountains by name."""
    data = _get_json(GEOCODE_URL, {"name": query, "count": 8, "language": "en"})
    return data.get("results", [])


def _convert(value, factor, offset=0, digits=0):
    """Convert a number, passing missing values (None) through."""
    if value is None:
        return None
    result = round(value * factor + offset, digits)
    return int(result) if digits == 0 else result


def _total(values):
    """Sum snowfall; None if any day is missing, so we never under-report."""
    if not values or any(v is None for v in values):
        return None
    return sum(values)


def get_report(lat, lon, elevation_m=None, units="imperial"):
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,apparent_temperature,weather_code,"
                   "wind_speed_10m,wind_gusts_10m,snow_depth",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,"
                 "snowfall_sum,wind_gusts_10m_max",
        "timezone": "auto",
        "past_days": PAST_DAYS,
        "forecast_days": FORECAST_DAYS,
    }
    if elevation_m is not None:
        params["elevation"] = round(elevation_m)
    return build_report(_get_json(FORECAST_URL, params), units)


def build_report(data, units="imperial"):
    imperial = units == "imperial"
    # API units: snowfall cm, snow depth m, temperature C, wind km/h
    snow = lambda cm: _convert(cm, 1 / 2.54 if imperial else 1, digits=1)
    depth = lambda m: _convert(m, 39.3701 if imperial else 100)
    temp = lambda c: _convert(c, 1.8, 32) if imperial else _convert(c, 1)
    wind = lambda kmh: _convert(kmh, 0.621371 if imperial else 1)

    try:
        current = data["current"]
        daily = data["daily"]
        today = date.fromisoformat(current["time"][:10])
        days = []
        for i, day_text in enumerate(daily["time"]):
            day = date.fromisoformat(day_text)
            days.append({
                "date": day,
                "label": "Today" if day == today else day.strftime("%a %b ") + str(day.day),
                "condition": CONDITIONS.get(daily["weather_code"][i], "Unknown"),
                "snow_cm": daily["snowfall_sum"][i],
                "snow": snow(daily["snowfall_sum"][i]),
                "high": temp(daily["temperature_2m_max"][i]),
                "low": temp(daily["temperature_2m_min"][i]),
                "gust": wind(daily["wind_gusts_10m_max"][i]),
            })

        past = [d for d in days if d["date"] < today]
        upcoming = [d for d in days if d["date"] >= today]
        biggest = max((d["snow_cm"] or 0 for d in upcoming), default=0)
        for d in upcoming:
            # Bar width, as a percentage of the snowiest day ahead
            d["bar"] = round(100 * (d["snow_cm"] or 0) / biggest) if biggest else 0

        return {
            "updated": current["time"].replace("T", " "),
            "timezone": data.get("timezone_abbreviation", ""),
            "condition": CONDITIONS.get(current["weather_code"], "Unknown"),
            "temp": temp(current["temperature_2m"]),
            "feels_like": temp(current["apparent_temperature"]),
            "wind": wind(current["wind_speed_10m"]),
            "gust": wind(current["wind_gusts_10m"]),
            "depth": depth(current["snow_depth"]),
            "past_total": snow(_total([d["snow_cm"] for d in past])),
            "next_total": snow(_total([d["snow_cm"] for d in upcoming])),
            "past": past,
            "upcoming": upcoming,
            "past_days": len(past),
            "forecast_days": len(upcoming),
            "u": {"snow": "in" if imperial else "cm",
                  "temp": "°F" if imperial else "°C",
                  "wind": "mph" if imperial else "km/h"},
        }
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise WeatherError("The weather service sent data we couldn't read.") from exc

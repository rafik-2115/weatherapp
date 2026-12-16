from dataclasses import dataclass
from datetime import datetime
from typing import Any
import requests

OPEN_METEO_URL = 'https://api.open-meteo.com/v1/forecast'
HOURLY_FIELDS = [
    'temperature_2m',
    'apparent_temperature',
    'precipitation',
    'wind_speed_10m',
    'relative_humidity_2m',
    'surface_pressure',
    'weather_code',
]

@dataclass
class HourlyPoint:
    observed_at: datetime
    temperature_c: float | None
    apparent_temperature_c: float | None
    precipitation_mm: float | None
    wind_speed_kmh: float | None
    humidity_pct: float | None
    pressure_hpa: float | None
    weather_code: int | None


def fetch_hourly(latitude: float, longitude: float, past_hours: int = 48, forecast_hours: int = 0, timezone: str = 'Europe/Warsaw') -> list[HourlyPoint]:
    """Fetch hourly weather data from Open-Meteo for a single location."""
    params = {
        'latitude': latitude,
        'longitude': longitude,
        'hourly': ','.join(HOURLY_FIELDS),
        'timezone': timezone,
        'past_hours': max(1, int(past_hours)),
        'forecast_hours': max(0, int(forecast_hours)),
    }
    resp = requests.get(OPEN_METEO_URL, params=params, timeout=20)
    resp.raise_for_status()
    data = resp.json()
    return parse_hourly_response(data)


def parse_hourly_response(data: dict[str, Any]) -> list[HourlyPoint]:
    hourly = data.get('hourly') or {}
    times = hourly.get('time') or []
    points: list[HourlyPoint] = []
    for i, t in enumerate(times):
        observed_at = _parse_time(t)
        if observed_at is None:
            continue
        points.append(HourlyPoint(
            observed_at=observed_at,
            temperature_c=_get_num(hourly, 'temperature_2m', i),
            apparent_temperature_c=_get_num(hourly, 'apparent_temperature', i),
            precipitation_mm=_get_num(hourly, 'precipitation', i),
            wind_speed_kmh=_get_num(hourly, 'wind_speed_10m', i),
            humidity_pct=_get_num(hourly, 'relative_humidity_2m', i),
            pressure_hpa=_get_num(hourly, 'surface_pressure', i),
            weather_code=_get_int(hourly, 'weather_code', i),
        ))
    return points


def _parse_time(value: str) -> datetime | None:
    # Open-Meteo returns ISO-like local time when timezone is set, e.g. 2026-05-08T14:00
    try:
        dt = datetime.fromisoformat(value)
    except Exception:
        return None
    # Make timezone-aware in configured TZ if naive (Django will handle with USE_TZ)
    if dt.tzinfo is None:
        from django.utils import timezone as dj_tz
        try:
            dt = dj_tz.make_aware(dt, dj_tz.get_current_timezone())
        except Exception:
            # fall back to naive; Django may warn but better than dropping
            pass
    return dt


def _get_num(hourly: dict[str, Any], key: str, idx: int) -> float | None:
    arr = hourly.get(key) or []
    if idx >= len(arr):
        return None
    v = arr[idx]
    if v is None:
        return None
    try:
        return float(v)
    except Exception:
        return None


def _get_int(hourly: dict[str, Any], key: str, idx: int) -> int | None:
    arr = hourly.get(key) or []
    if idx >= len(arr):
        return None
    v = arr[idx]
    if v is None:
        return None
    try:
        return int(v)
    except Exception:
        return None

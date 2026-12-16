from datetime import timedelta
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from .models import Location, WeatherSnapshot

METRICS = {
    'temperature_c': {'label': 'Temperatura (°C)', 'unit': '°C', 'decimals': 1},
    'apparent_temperature_c': {'label': 'Odczuwalna (°C)', 'unit': '°C', 'decimals': 1},
    'precipitation_mm': {'label': 'Opady (mm)', 'unit': 'mm', 'decimals': 2},
    'wind_speed_kmh': {'label': 'Wiatr (km/h)', 'unit': 'km/h', 'decimals': 1},
    'humidity_pct': {'label': 'Wilgotność (%)', 'unit': '%', 'decimals': 0},
    'pressure_hpa': {'label': 'Ciśnienie (hPa)', 'unit': 'hPa', 'decimals': 0},
}
RANGE_HOURS = {'24h': 24, '7d': 24 * 7, '30d': 24 * 30}


def _resolve_pair(loc1_key=None, loc2_key=None):
    default_first, default_second = Location.default_pair()
    first = get_object_or_404(Location, key=loc1_key, active=True) if loc1_key else default_first
    second = get_object_or_404(Location, key=loc2_key, active=True) if loc2_key else default_second
    if not first or not second:
        raise Http404('W bazie danych muszą być co najmniej dwie aktywne lokalizacje.')
    if first.pk == second.pk:
        raise Http404('Lokalizacja 1 i 2 muszą się różnić.')
    return first, second


def _snapshot_dict(loc):
    snap = loc.snapshots.order_by('-observed_at').first()
    if not snap:
        return None
    return {
        'key': loc.key,
        'name': loc.name,
        'observed_at': timezone.localtime(snap.observed_at).strftime('%Y-%m-%d %H:%M'),
        'temperature_c': snap.temperature_c,
        'apparent_temperature_c': snap.apparent_temperature_c,
        'precipitation_mm': snap.precipitation_mm,
        'wind_speed_kmh': snap.wind_speed_kmh,
        'humidity_pct': snap.humidity_pct,
        'pressure_hpa': snap.pressure_hpa,
        'weather_code': snap.weather_code,
    }


def dashboard(request, loc1=None, loc2=None):
    first, second = _resolve_pair(loc1, loc2)
    context = {
        'loc1': first,
        'loc2': second,
        'default_metric': 'temperature_c',
        'default_range': '24h',
    }
    return render(request, 'weather/dashboard.html', context)


def weather_api(request, loc1=None, loc2=None):
    loc1_key = loc1 or request.GET.get('loc1')
    loc2_key = loc2 or request.GET.get('loc2')
    first, second = _resolve_pair(loc1_key, loc2_key)

    metric = request.GET.get('metric', 'temperature_c')
    range_key = request.GET.get('range', '24h')
    if metric not in METRICS:
        metric = 'temperature_c'
    hours = RANGE_HOURS.get(range_key, 24)

    now = timezone.now()
    since = now - timedelta(hours=hours)
    roles = (('first', first), ('second', second))
    palette = {
        'first': {'border': '#2563eb', 'bg': 'rgba(37,99,235,0.15)'},
        'second': {'border': '#dc2626', 'bg': 'rgba(220,38,38,0.15)'},
    }

    label_set = set()
    per_role_points = {}
    series = []

    for role, loc in roles:
        rows = list(
            WeatherSnapshot.objects
            .filter(location=loc, observed_at__gte=since)
            .order_by('observed_at')
            .values('observed_at', metric)
        )
        points = {}
        for row in rows:
            label = timezone.localtime(row['observed_at']).strftime('%Y-%m-%d %H:%M')
            label_set.add(label)
            points[label] = row[metric]
        per_role_points[role] = points
        color = palette[role]
        series.append({
            'key': loc.key,
            'role': role,
            'name': loc.name,
            'color': color['border'],
            'bg': color['bg'],
            'data': None,  # ustawione po zbudowaniu etykiet
            '_points': points,
        })

    labels = sorted(label_set)
    for item in series:
        points = item.pop('_points')
        item['data'] = [points.get(label) for label in labels]

    delta = []
    for label in labels:
        a = per_role_points['first'].get(label)
        b = per_role_points['second'].get(label)
        delta.append((a - b) if (a is not None and b is not None) else None)

    return JsonResponse({
        'metric': metric,
        'metric_meta': METRICS[metric],
        'range': range_key,
        'hours': hours,
        'pair': {'first': {'key': first.key, 'name': first.name}, 'second': {'key': second.key, 'name': second.name}},
        'labels': labels,
        'series': series,
        'delta': delta,
        'latest': {'first': _snapshot_dict(first), 'second': _snapshot_dict(second)},
        'generated_at': timezone.localtime(now).strftime('%Y-%m-%d %H:%M:%S'),
    })

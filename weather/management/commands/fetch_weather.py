from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from weather.models import Location, WeatherSnapshot
from weather.services.open_meteo import fetch_hourly


class Command(BaseCommand):
    help = 'Fetch weather data from Open-Meteo for all active locations and store snapshots in SQLite.'

    def add_arguments(self, parser):
        parser.add_argument('--past-hours', type=int, default=48, help='How many past hours to fetch (default: 48).')
        parser.add_argument('--forecast-hours', type=int, default=0, help='How many forecast hours to fetch (default: 0).')
        parser.add_argument('--only', type=str, default='', help='Comma-separated location keys to fetch (e.g. home,school).')

    def handle(self, *args, **options):
        past_hours = options['past_hours']
        forecast_hours = options['forecast_hours']
        only = {s.strip() for s in options['only'].split(',') if s.strip()}

        Location.ensure_configured()
        qs = Location.objects.filter(active=True).order_by('id')
        if only:
            qs = qs.filter(key__in=only)

        locations = list(qs)
        if not locations:
            self.stdout.write(self.style.WARNING('No locations to fetch.'))
            return

        total_created = 0
        total_seen = 0
        errors = 0
        tz_name = timezone.get_current_timezone_name()

        for loc in locations:
            try:
                points = fetch_hourly(
                    latitude=loc.latitude,
                    longitude=loc.longitude,
                    past_hours=past_hours,
                    forecast_hours=forecast_hours,
                    timezone=tz_name,
                )
            except Exception as e:
                errors += 1
                self.stderr.write(self.style.ERROR(f'[{loc.key}] fetch failed: {e}'))
                continue

            created = 0
            with transaction.atomic():
                for p in points:
                    total_seen += 1
                    _, was_created = WeatherSnapshot.objects.update_or_create(
                        location=loc,
                        observed_at=p.observed_at,
                        source=WeatherSnapshot.SOURCE_OPEN_METEO,
                        defaults={
                            'temperature_c': p.temperature_c,
                            'apparent_temperature_c': p.apparent_temperature_c,
                            'precipitation_mm': p.precipitation_mm,
                            'wind_speed_kmh': p.wind_speed_kmh,
                            'humidity_pct': p.humidity_pct,
                            'pressure_hpa': p.pressure_hpa,
                            'weather_code': p.weather_code,
                        },
                    )
                    if was_created:
                        created += 1
            total_created += created
            self.stdout.write(self.style.SUCCESS(
                f'[{loc.key}] {loc.name}: fetched {len(points)} points, created {created}, updated {len(points)-created}'
            ))

        now = timezone.localtime().strftime('%Y-%m-%d %H:%M:%S %Z')
        summary = f'Done at {now}. locations={len(locations)} seen={total_seen} created={total_created} errors={errors}'
        if errors:
            self.stdout.write(self.style.WARNING(summary))
        else:
            self.stdout.write(self.style.SUCCESS(summary))

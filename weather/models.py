from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class Location(models.Model):
    key = models.SlugField(max_length=32, unique=True)  # np. home, school, Warszawa
    name = models.CharField(max_length=120)
    latitude = models.FloatField()
    longitude = models.FloatField()
    active = models.BooleanField(default=True)
    is_default_first = models.BooleanField(default=False, verbose_name='Domyślna lokalizacja 1')
    is_default_second = models.BooleanField(default=False, verbose_name='Domyślna lokalizacja 2')

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f"{self.name} ({self.key})"

    def clean(self):
        if self.is_default_first and self.is_default_second:
            raise ValidationError('Jedna lokalizacja nie może być jednocześnie domyślną 1 i 2.')
        for field, label in (
            ('is_default_first', 'domyślną lokalizacją 1'),
            ('is_default_second', 'domyślną lokalizacją 2'),
        ):
            if getattr(self, field):
                qs = type(self).objects.filter(**{field: True})
                if self.pk:
                    qs = qs.exclude(pk=self.pk)
                if qs.exists():
                    raise ValidationError(f'Inna lokalizacja jest już {label}. Najpierw zdejmij z niej zaznaczenie.')

    @classmethod
    def ensure_configured(cls):
        """Dodaje lokalizacje z settings, jeśli ich jeszcze nie ma w bazie."""
        cfg = getattr(settings, 'WEATHER_LOCATIONS', {})
        for key, meta in cfg.items():
            loc, created = cls.objects.get_or_create(
                key=key,
                defaults={
                    'name': meta['name'],
                    'latitude': meta['latitude'],
                    'longitude': meta['longitude'],
                    'active': True,
                    'is_default_first': key == 'home',
                    'is_default_second': key == 'school',
                },
            )
            if created:
                continue

            update_fields = []
            if key == 'home' and not loc.is_default_first and not cls.objects.filter(is_default_first=True).exclude(pk=loc.pk).exists():
                loc.is_default_first = True
                update_fields.append('is_default_first')
            if key == 'school' and not loc.is_default_second and not cls.objects.filter(is_default_second=True).exclude(pk=loc.pk).exists():
                loc.is_default_second = True
                update_fields.append('is_default_second')
            if update_fields:
                loc.save(update_fields=update_fields)

    @classmethod
    def default_pair(cls):
        """Zwraca (lokalizacja1, lokalizacja2) ustawione w bazie."""
        cls.ensure_configured()
        first = cls.objects.filter(active=True, is_default_first=True).first()
        second = cls.objects.filter(active=True, is_default_second=True).first()

        if not first:
            first = cls.objects.filter(active=True, key='home').first()
        if not second:
            second = cls.objects.filter(active=True, key='school').first()

        active = list(cls.objects.filter(active=True).order_by('id'))
        if not first and active:
            first = active[0]
        if not second and len(active) > 1:
            second = active[1]
        if first and second and first.pk == second.pk:
            second = next((loc for loc in active if loc.pk != first.pk), None)

        return first, second


class WeatherSnapshot(models.Model):
    SOURCE_OPEN_METEO = 'open-meteo'
    SOURCE_CHOICES = [(SOURCE_OPEN_METEO, 'Open-Meteo')]

    location = models.ForeignKey(Location, on_delete=models.CASCADE, related_name='snapshots')
    observed_at = models.DateTimeField(db_index=True)
    fetched_at = models.DateTimeField(auto_now_add=True)
    temperature_c = models.FloatField(null=True, blank=True)
    apparent_temperature_c = models.FloatField(null=True, blank=True)
    precipitation_mm = models.FloatField(null=True, blank=True)
    wind_speed_kmh = models.FloatField(null=True, blank=True)
    humidity_pct = models.FloatField(null=True, blank=True)
    pressure_hpa = models.FloatField(null=True, blank=True)
    weather_code = models.IntegerField(null=True, blank=True)
    source = models.CharField(max_length=32, choices=SOURCE_CHOICES, default=SOURCE_OPEN_METEO)

    class Meta:
        ordering = ['-observed_at']
        constraints = [
            models.UniqueConstraint(fields=['location', 'observed_at', 'source'], name='uniq_snapshot_loc_time_source')
        ]
        indexes = [
            models.Index(fields=['location', '-observed_at']),
        ]

    def __str__(self):
        return f"{self.location.key} @ {self.observed_at:%Y-%m-%d %H:%M}"

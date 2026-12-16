from django.contrib import admin
from .models import Location, WeatherSnapshot


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ('key', 'name', 'is_default_first', 'is_default_second', 'active', 'latitude', 'longitude')
    list_filter = ('active', 'is_default_first', 'is_default_second')
    search_fields = ('key', 'name')
    fieldsets = (
        (None, {'fields': ('key', 'name', 'latitude', 'longitude', 'active')}),
        ('Domyślne porównanie na stronie głównej', {
            'fields': ('is_default_first', 'is_default_second'),
            'description': 'Zaznacz dokładnie jedną lokalizację jako domyślną 1 i jedną jako domyślną 2. Adres URL: /klucz1/klucz2/',
        }),
    )


@admin.register(WeatherSnapshot)
class WeatherSnapshotAdmin(admin.ModelAdmin):
    list_display = ('location', 'observed_at', 'temperature_c', 'apparent_temperature_c', 'precipitation_mm', 'wind_speed_kmh', 'humidity_pct', 'source')
    list_filter = ('location', 'source')
    ordering = ('-observed_at',)

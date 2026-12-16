# Generated manually
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='Location',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('key', models.SlugField(max_length=32, unique=True)),
                ('name', models.CharField(max_length=120)),
                ('latitude', models.FloatField()),
                ('longitude', models.FloatField()),
                ('active', models.BooleanField(default=True)),
            ],
            options={
                'ordering': ['id'],
            },
        ),
        migrations.CreateModel(
            name='WeatherSnapshot',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('observed_at', models.DateTimeField(db_index=True)),
                ('fetched_at', models.DateTimeField(auto_now_add=True)),
                ('temperature_c', models.FloatField(blank=True, null=True)),
                ('apparent_temperature_c', models.FloatField(blank=True, null=True)),
                ('precipitation_mm', models.FloatField(blank=True, null=True)),
                ('wind_speed_kmh', models.FloatField(blank=True, null=True)),
                ('humidity_pct', models.FloatField(blank=True, null=True)),
                ('pressure_hpa', models.FloatField(blank=True, null=True)),
                ('weather_code', models.IntegerField(blank=True, null=True)),
                ('source', models.CharField(choices=[('open-meteo', 'Open-Meteo')], default='open-meteo', max_length=32)),
                ('location', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='snapshots', to='weather.location')),
            ],
            options={
                'ordering': ['-observed_at'],
                'indexes': [models.Index(fields=['location', '-observed_at'], name='weather_wea_locatio_caa19f_idx')],
                'constraints': [models.UniqueConstraint(fields=('location', 'observed_at', 'source'), name='uniq_snapshot_loc_time_source')],
            },
        ),
    ]

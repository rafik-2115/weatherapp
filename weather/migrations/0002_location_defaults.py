from django.db import migrations, models


def set_defaults(apps, schema_editor):
    Location = apps.get_model('weather', 'Location')
    active = list(Location.objects.filter(active=True).order_by('id'))

    if not Location.objects.filter(is_default_first=True).exists():
        loc = Location.objects.filter(active=True, key='home').first() or (active[0] if active else None)
        if loc:
            Location.objects.filter(pk=loc.pk).update(is_default_first=True)

    if not Location.objects.filter(is_default_second=True).exists():
        loc = Location.objects.filter(active=True, key='school').first()
        if not loc and len(active) > 1:
            loc = active[1]
        if loc:
            Location.objects.filter(pk=loc.pk).update(is_default_second=True)


class Migration(migrations.Migration):

    dependencies = [
        ('weather', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='location',
            name='is_default_first',
            field=models.BooleanField(default=False, verbose_name='Domyślna lokalizacja 1'),
        ),
        migrations.AddField(
            model_name='location',
            name='is_default_second',
            field=models.BooleanField(default=False, verbose_name='Domyślna lokalizacja 2'),
        ),
        migrations.RunPython(set_defaults, migrations.RunPython.noop),
    ]

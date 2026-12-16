# WeatherApp

Prosta aplikacja webowa do porównywania pogody dla dwóch lokalizacji. Dane są pobierane z Open-Meteo, zapisywane lokalnie w SQLite i prezentowane na dashboardzie z wykresami.

## Produkcja

- Adres: http://92.6.60.167
- Repozytorium: https://github.com/rafik-2115/weatherapp

## Co robi aplikacja

- Przechowuje lokalizacje (nazwa, klucz, współrzędne) w bazie danych.
- Cyklicznie pobiera dane pogodowe z API Open-Meteo i zapisuje snapshoty godzinowe do SQLite.
- Pokazuje dashboard porównujący dwie lokalizacje (karty z aktualnymi wartościami + wykres historii).
- Pozwala porównywać dowolne dwie aktywne lokalizacje przez URL: `/<klucz1>/<klucz2>/`.
- Udostępnia endpoint JSON do pobierania danych do wykresu.

Domyślne lokalizacje (konfigurowane w kodzie/bazie):
- `home` — Brójce (dom)
- `school` — CKZiU Zbąszynek (szkoła)

## Technologie

- **Python 3**
- **Django 5.2** — backend, ORM, panel admina, routing, szablony
- **SQLite** — lokalna baza danych (`data/db.sqlite3`)
- **Open-Meteo API** — źródło danych pogodowych (bez klucza API)
- **requests** — pobieranie danych z Open-Meteo
- **Gunicorn** — serwer aplikacji WSGI (produkcja)
- **Nginx** — reverse proxy / serwowanie plików statycznych (produkcja)
- **WhiteNoise** — obsługa statycznych plików przez Django/Gunicorn
- **python-dotenv** — ładowanie zmiennych z pliku `.env`
- **Tailwind CSS (CDN)** — stylowanie interfejsu
- **Vue 3 (CDN)** — reaktywność UI na stronie dashboardu
- **Chart.js (CDN)** — wykresy porównawcze
- **systemd** — uruchamianie aplikacji i cykliczne pobieranie danych (timer/service)

## Struktura projektu

```text
weatherapp/
├── manage.py                       # Wejście do komend Django
├── requirements.txt                # Zależności Pythona
├── .gitignore
├── config/                         # Konfiguracja projektu Django
│   ├── settings.py                 # Ustawienia (env, DB, aplikacje, lokalizacje domyślne)
│   ├── urls.py                     # Główny routing (admin + weather)
│   ├── wsgi.py                     # WSGI entrypoint (Gunicorn)
│   └── asgi.py                     # ASGI entrypoint
├── weather/                        # Główna aplikacja Django
│   ├── models.py                   # Modele: Location, WeatherSnapshot
│   ├── views.py                    # Dashboard + API JSON
│   ├── urls.py                     # Routing aplikacji
│   ├── admin.py                    # Konfiguracja panelu admina
│   ├── apps.py                     # Konfiguracja aplikacji
│   ├── services/
│   │   └── open_meteo.py           # Klient Open-Meteo + parser odpowiedzi
│   ├── management/commands/
│   │   └── fetch_weather.py        # Komenda: pobierz pogodę i zapisz do DB
│   ├── migrations/                 # Migracje bazy danych
│   └── templates/weather/
│       └── dashboard.html          # Szablon dashboardu (Vue + Chart.js)
└── deploy/                         # Pliki wdrożeniowe (przykłady dla serwera)
    ├── nginx-weatherapp.conf       # Konfiguracja Nginx
    ├── weatherapp.service          # systemd: Gunicorn
    ├── weatherapp-fetch.service    # systemd: jednorazowe pobranie pogody
    └── weatherapp-fetch.timer      # systemd: cykliczne uruchamianie fetch (co 30 min)
```

## Jak to działa (przepływ danych)

1. **Lokalizacje** są przechowywane w modelu `Location` (klucz, nazwa, lat/lon, aktywna, domyślna 1/2).
   - Przy starcie logiki aplikacja upewnia się, że lokalizacje z `settings.WEATHER_LOCATIONS` istnieją w DB (`Location.ensure_configured()`).
2. **Pobieranie pogody** wykonuje komenda:
   - `python manage.py fetch_weather`
   - pobiera dane godzinowe z Open-Meteo dla aktywnych lokalizacji,
   - zapisuje/aktualizuje rekordy `WeatherSnapshot` (unikalność: lokalizacja + czas obserwacji + źródło).
3. **Dashboard** (`/` lub `/<loc1>/<loc2>/`) odczytuje najnowsze snapshoty i renderuje stronę.
4. **Frontend** (Vue) dociąga dane wykresu z endpointu API i rysuje je w Chart.js.
5. **systemd timer** uruchamia cyklicznie `fetch_weather`, dzięki czemu baza jest aktualizowana.

## Modele danych

### `Location`
- `key` — unikalny slug (np. `home`, `school`)
- `name` — nazwa wyświetlana
- `latitude`, `longitude` — współrzędne
- `active` — czy lokalizacja jest używana
- `is_default_first`, `is_default_second` — domyślna para na stronie głównej

### `WeatherSnapshot`
- `location` (FK do Location)
- `observed_at` — czas obserwacji (z API)
- `fetched_at` — czas zapisu do bazy
- `temperature_c`, `apparent_temperature_c`
- `precipitation_mm`, `wind_speed_kmh`
- `humidity_pct`, `pressure_hpa`, `weather_code`
- `source` — aktualnie `open-meteo`

## Endpointy

- `GET /` — dashboard dla domyślnej pary lokalizacji
- `GET /<loc1>/<loc2>/` — dashboard dla wybranej pary (np. `/home/school/`)
- `GET /api/weather/?loc1=home&loc2=school&metric=temperature_c&range=24h` — dane JSON do wykresu
- `GET /admin/` — panel administracyjny Django

### Parametry API
- `metric`: `temperature_c`, `apparent_temperature_c`, `precipitation_mm`, `wind_speed_kmh`, `humidity_pct`, `pressure_hpa`
- `range`: `24h`, `7d`, `30d`

## Uruchomienie lokalne (dev)

### 1. Wymagania
- Python 3.11+ (zalecane)

### 2. Instalacja
```bash
python -m venv venv
# Windows PowerShell:
# .\venv\Scripts\Activate.ps1
# Linux/macOS:
# source venv/bin/activate

pip install -r requirements.txt
```

### 3. Konfiguracja `.env` (opcjonalnie)
Utwórz plik `.env` w katalogu głównym (jest ignorowany przez git):

```env
SECRET_KEY=zmien-na-tajny-klucz
DEBUG=1
ALLOWED_HOSTS=localhost,127.0.0.1
TZ=Europe/Warsaw
```

### 4. Migracje i start
```bash
python manage.py migrate
python manage.py createsuperuser   # opcjonalnie, do panelu admina
python manage.py fetch_weather      # pobierz pierwsze dane
python manage.py runserver
```

Aplikacja: http://127.0.0.1:8000

## Komenda pobierania danych

```bash
python manage.py fetch_weather
python manage.py fetch_weather --past-hours 48 --forecast-hours 0
python manage.py fetch_weather --only home,school
```

Parametry:
- `--past-hours` — ile godzin wstecz pobrać (domyślnie 48)
- `--forecast-hours` — ile godzin prognozy pobrać (domyślnie 0)
- `--only` — lista kluczy lokalizacji do pobrania

## Konfiguracja

Najważniejsze ustawienia w `config/settings.py`:
- `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS` — z env / domyślne wartości
- `TIME_ZONE` — domyślnie `Europe/Warsaw`
- `DATABASES` — SQLite w `data/db.sqlite3`
- `WEATHER_LOCATIONS` — domyślne lokalizacje dodawane do bazy

## Wdrożenie (produkcja)

W katalogu `deploy/` są gotowe pliki przykładowe:

- `nginx-weatherapp.conf` — proxy na Gunicorn `127.0.0.1:8001`, statyki z `/home/ubuntu/weatherapp/staticfiles/`
- `weatherapp.service` — uruchamia Gunicorn
- `weatherapp-fetch.service` — uruchamia `manage.py fetch_weather`
- `weatherapp-fetch.timer` — odpala fetch co 30 minut

Aktualne założenia plików deploy:
- użytkownik: `ubuntu`
- katalog aplikacji: `/home/ubuntu/weatherapp`
- venv: `/home/ubuntu/weatherapp/venv`
- port aplikacji: `127.0.0.1:8001`

Przykładowy przebieg na serwerze (skrót):
```bash
# w katalogu /home/ubuntu/weatherapp
python -m venv venv
./venv/bin/pip install -r requirements.txt
./venv/bin/python manage.py migrate
./venv/bin/python manage.py collectstatic --noinput
./venv/bin/python manage.py fetch_weather

# skopiować pliki z deploy/ do systemd/nginx i aktywować usługi
```

## Panel admina

W panelu `/admin/` można:
- dodawać/edytować lokalizacje,
- ustawić **Domyślną lokalizację 1** i **Domyślną lokalizację 2** dla strony głównej,
- podglądać zapisane snapshoty pogody.

## Uwagi

- `.env`, baza `data/db.sqlite3`, `venv/` i `staticfiles/` są ignorowane przez git.
- Źródło danych pogodowych: [Open-Meteo](https://open-meteo.com/).

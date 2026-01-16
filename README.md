# Wallpaper Changer with P5R Calendar Overlay

This script automatically changes your wallpaper based on time of day (sunrise/sunset) and overlays a Persona 5 Royal-style calendar with current weather information. The calendar updates every hour (configurable).

## Features

- **Automatic day/night wallpaper switching** based on sunrise/sunset times
- **Hourly calendar updates** with current date and weather
- **Weather integration** via OpenWeatherMap API (optional)
- **Original wallpapers preserved** - modified versions saved to temp directory
- **Customizable calendar position** on your wallpaper

## Requirements

Install the required Python packages:

```bash
pip install Pillow astral pytz requests opencv-python numpy
```

## Setup

### 1. Get an OpenWeatherMap API Key (Optional)

If you want weather integration:
1. Sign up at [OpenWeatherMap](https://openweathermap.org/api)
2. Get a free API key from your account dashboard

### 2. First Run Configuration

On first run, you must provide:
- Day and night wallpaper paths
- Your location (latitude and longitude)
- Your timezone
- (Optional) OpenWeatherMap API key

Example:

```bash
./wallpaper_with_calendar.py \
    --day-wallpaper /path/to/day_wallpaper.jpg \
    --night-wallpaper /path/to/night_wallpaper.jpg \
    --lat 50.8503 \
    --lon 4.3517 \
    --tz Europe/Brussels \
    --api-key YOUR_OPENWEATHERMAP_API_KEY
```

The configuration is saved to `~/.wallpaper_calendar.json` and will be used for subsequent runs.

## Usage

### Basic Usage

After initial configuration, simply run:

```bash
./wallpaper_with_calendar.py
```

The script will:
1. Determine if it's day or night based on sunrise/sunset
2. Fetch current weather (if API key configured)
3. Generate a P5R calendar sprite
4. Overlay the calendar on the appropriate wallpaper
5. Set the wallpaper
6. Wait 1 hour and repeat

### Command-Line Options

- `--day-wallpaper PATH`: Path to day wallpaper (original file, won't be modified)
- `--night-wallpaper PATH`: Path to night wallpaper (original file, won't be modified)
- `--lat LATITUDE`: Your latitude (e.g., 50.8503 for Brussels)
- `--lon LONGITUDE`: Your longitude (e.g., 4.3517 for Brussels)
- `--tz TIMEZONE`: Your timezone (e.g., Europe/Brussels, America/New_York)
- `--api-key KEY`: OpenWeatherMap API key for weather data
- `--update-interval SECONDS`: Update interval in seconds (default: 3600 = 1 hour)
- `--calendar-x X`: X position for calendar top-left corner (default: 50)
- `--calendar-y Y`: Y position for calendar top-left corner (default: 50)

### Examples

**Change calendar position:**
```bash
./wallpaper_with_calendar.py --calendar-x 100 --calendar-y 100
```

**Update every 30 minutes:**
```bash
./wallpaper_with_calendar.py --update-interval 1800
```

**Update wallpaper paths:**
```bash
./wallpaper_with_calendar.py \
    --day-wallpaper /new/path/to/day.jpg \
    --night-wallpaper /new/path/to/night.jpg
```

## Running as a Background Service

### Using systemd (Recommended)

Create a systemd user service file at `~/.config/systemd/user/wallpaper-calendar.service`:

```ini
[Unit]
Description=Wallpaper Changer with P5R Calendar
After=graphical-session.target

[Service]
Type=simple
ExecStart=/usr/bin/python3 /home/YOUR_USERNAME/Documents/Others/persona_ui_experiments/wallpaper_with_calendar.py
Restart=always
RestartSec=10

[Install]
WantedBy=default.target
```

Replace `YOUR_USERNAME` with your actual username.

Enable and start the service:

```bash
systemctl --user daemon-reload
systemctl --user enable wallpaper-calendar.service
systemctl --user start wallpaper-calendar.service
```

Check status:
```bash
systemctl --user status wallpaper-calendar.service
```

View logs:
```bash
journalctl --user -u wallpaper-calendar.service -f
```

### Using screen/tmux

For a simpler approach, run in a detached screen session:

```bash
screen -dmS wallpaper ./wallpaper_with_calendar.py
```

Reattach to view:
```bash
screen -r wallpaper
```

#!/usr/bin/env python3
"""
Wallpaper Changer with P5R Calendar Overlay
Automatically changes wallpapers based on time of day and overlays a P5R-style calendar
with current weather, updating every hour.
"""

import subprocess
import os
import sys
import time
import argparse
from datetime import datetime, timedelta
from astral import LocationInfo
from astral.sun import sun
import pytz
import json
import requests
from PIL import Image
from generate_p5r_calendar import generate_calendar_image

def write_config(prefsfile, config):
    """Write configuration to prefsfile as JSON"""
    with open(prefsfile, "wt") as f:
        json.dump(config, f, indent=2)

def read_config(prefsfile):
    """Read configuration from prefsfile"""
    try:
        with open(prefsfile, "rt") as f:
            return json.load(f)
    except FileNotFoundError:
        return None

def set_wallpaper(wall_path):
    """Set the wallpaper using gsettings"""
    # Convert to file:// URI if not already
    if not wall_path.startswith("file://"):
        wall_path = f"file://{os.path.abspath(wall_path)}"
    
    # Set both light and dark mode wallpapers
    subprocess.run([
        "gsettings", "set", "org.gnome.desktop.background", 
        "picture-uri", wall_path
    ])
    subprocess.run([
        "gsettings", "set", "org.gnome.desktop.background", 
        "picture-uri-dark", wall_path
    ])

def get_sun_times(latitude, longitude, timezone_str):
    """Get today's sunrise and sunset times in local timezone"""
    location = LocationInfo(latitude=latitude, longitude=longitude)
    tz = pytz.timezone(timezone_str)
    s = sun(location.observer, date=datetime.now(tz), tzinfo=tz)
    sunrise = s['sunrise']
    sunset = s['sunset']
    return sunrise, sunset

def datetime_to_secs(dt):
    """Convert datetime to seconds since midnight (timezone aware)"""
    return dt.hour * 3600 + dt.minute * 60 + dt.second

def get_weather(api_key, latitude, longitude):
    """
    Fetch current weather from OpenWeatherMap API.
    Returns weather type compatible with P5R calendar (Sunny, Cloudy, Rainy, Snow)
    """
    try:
        url = f"http://api.openweathermap.org/data/2.5/weather?lat={latitude}&lon={longitude}&appid={api_key}"
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        # Map OpenWeatherMap weather codes to P5R weather types
        weather_id = data['weather'][0]['id']
        
        # Thunderstorm (200-232), Drizzle (300-321), Rain (500-531)
        if 200 <= weather_id < 600:
            return "Rainy"
        # Snow (600-622)
        elif 600 <= weather_id < 700:
            return "Snow"
        # Clouds (801-804)
        elif 802 <= weather_id <= 804:
            return "Cloudy"
        # Clear (800), Atmosphere (700-781)
        else:
            return "Sunny"
    except Exception as e:
        print(f"Warning: Could not fetch weather: {e}")
        print("Defaulting to Sunny")
        return "Sunny"

def get_time_period(hour, is_daytime):
    """
    Determine P5R time period based on hour and whether it's daytime.
    Returns one of: Morning, Afternoon, Night, DayTime, LateNight, AfterSchool, LunchBreak, BeforeNoon
    """
    if is_daytime:
        if 6 <= hour < 8:
            return "Morning"
        elif 8 <= hour < 12:
            return "BeforeNoon"
        elif 12 <= hour < 13:
            return "LunchBreak"
        elif 13 <= hour < 15:
            return "Afternoon"
        else:
            return "DayTime"
    else:
        if 0 <= hour < 3:
            return "LateNight"
        else:
            return "Night"

def create_wallpaper_with_calendar(base_wallpaper_path, output_path, month, day, dayname, 
                                   weather, time_period, calendar_position=(50, 50)):
    """
    Create a new wallpaper by overlaying the P5R calendar on the base wallpaper.
    
    Args:
        base_wallpaper_path: Path to the original wallpaper
        output_path: Path where the new wallpaper will be saved
        month: Month number (1-12)
        day: Day number (1-31)
        dayname: Day of week name
        weather: Weather type (Sunny, Cloudy, Rainy, Snow)
        time_period: Time period for the calendar
        calendar_position: (x, y) position for the top-left of the calendar
    """
    # Generate the calendar sprite
    calendar_img = generate_calendar_image(
        month=month,
        day=day,
        dayname=dayname,
        weather=weather,
        time_period=time_period,
        theme="white",
        background=None
    )
    
    # Double the calendar size
    new_width = calendar_img.width * 2
    new_height = calendar_img.height * 2
    calendar_img = calendar_img.resize((new_width, new_height), Image.LANCZOS)
    
    # Load the base wallpaper
    wallpaper = Image.open(base_wallpaper_path).convert("RGBA")
    
    # Create a copy to work with
    result = wallpaper.copy()
    
    # Paste the calendar in the top-left corner
    result.paste(calendar_img, calendar_position, calendar_img)
    
    # Convert back to RGB if needed (some wallpaper formats don't support alpha)
    if result.mode == 'RGBA':
        # Create a white background
        bg = Image.new('RGB', result.size, (255, 255, 255))
        bg.paste(result, mask=result.split()[3])  # Use alpha channel as mask
        result = bg
    
    # Save the result
    result.save(output_path, 'PNG')
    print(f"Created wallpaper with calendar: {output_path}")

def main():
    parser = argparse.ArgumentParser(description='Automatic wallpaper changer with P5R calendar overlay')
    parser.add_argument('--day-wallpaper', help='Path to day wallpaper (original, will not be modified)')
    parser.add_argument('--night-wallpaper', help='Path to night wallpaper (original, will not be modified)')
    parser.add_argument('--lat', type=float, help='Latitude')
    parser.add_argument('--lon', type=float, help='Longitude')
    parser.add_argument('--tz', help='Timezone (e.g., Europe/Brussels, America/New_York)')
    parser.add_argument('--api-key', help='OpenWeatherMap API key')
    parser.add_argument('--update-interval', type=int, default=3600, 
                       help='Update interval in seconds (default: 3600 = 1 hour)')
    parser.add_argument('--calendar-x', type=int, default=None, 
                       help='X position for calendar (default: 50)')
    parser.add_argument('--calendar-y', type=int, default=None, 
                       help='Y position for calendar (default: 50)')
    args = parser.parse_args()
    
    # Configuration file
    prefsfile = os.path.expanduser("~/.wallpaper_calendar.json")
    
    # Load or create configuration
    config = read_config(prefsfile)
    if config is None:
        config = {}
    
    # Update config with provided arguments
    if args.day_wallpaper:
        config['day_wallpaper'] = os.path.abspath(args.day_wallpaper)
    if args.night_wallpaper:
        config['night_wallpaper'] = os.path.abspath(args.night_wallpaper)
    if args.lat is not None:
        config['latitude'] = args.lat
    if args.lon is not None:
        config['longitude'] = args.lon
    if args.tz is not None:
        config['timezone'] = args.tz
    if args.api_key:
        config['api_key'] = args.api_key
    if args.calendar_x is not None:
        config['calendar_x'] = args.calendar_x
    if args.calendar_y is not None:
        config['calendar_y'] = args.calendar_y
    
    config['update_interval'] = args.update_interval
    
    # Validate required settings
    required_fields = ['day_wallpaper', 'night_wallpaper', 'latitude', 'longitude', 'timezone']
    missing = [field for field in required_fields if field not in config]
    if missing:
        print(f"Error: Missing required configuration: {', '.join(missing)}")
        print("Please provide these on first run using command-line arguments.")
        sys.exit(1)
    
    # Set defaults
    if 'calendar_x' not in config:
        config['calendar_x'] = 50
    if 'calendar_y' not in config:
        config['calendar_y'] = 50
    
    # Save configuration
    write_config(prefsfile, config)
    
    # Create temporary directory for modified wallpapers
    temp_dir = os.path.expanduser("~/.wallpaper_temp")
    os.makedirs(temp_dir, exist_ok=True)
    
    print(f"Starting wallpaper changer with calendar overlay")
    print(f"Day wallpaper: {config['day_wallpaper']}")
    print(f"Night wallpaper: {config['night_wallpaper']}")
    print(f"Location: ({config['latitude']}, {config['longitude']})")
    print(f"Timezone: {config['timezone']}")
    print(f"Update interval: {config['update_interval']} seconds")
    if 'api_key' in config:
        print(f"Weather API: Enabled")
    else:
        print(f"Weather API: Disabled (will default to Sunny)")
    print()
    
    tz = pytz.timezone(config['timezone'])
    
    while True:
        try:
            # Get current time and date
            now = datetime.now(tz)
            
            # Get sunrise/sunset times for today
            sunrise, sunset = get_sun_times(config['latitude'], config['longitude'], config['timezone'])
            print(f"\n[{now.strftime('%Y-%m-%d %H:%M:%S %Z')}]")
            print(f"Sunrise: {sunrise.strftime('%H:%M')}, Sunset: {sunset.strftime('%H:%M')}")
            
            # Determine if it's daytime
            is_daytime = sunrise <= now <= sunset
            current_period = "day" if is_daytime else "night"
            print(f"Current period: {current_period}")
            
            # Select base wallpaper
            base_wallpaper = config['day_wallpaper'] if is_daytime else config['night_wallpaper']
            
            # Get weather
            if 'api_key' in config:
                weather = get_weather(config['api_key'], config['latitude'], config['longitude'])
            else:
                weather = "Sunny"
            print(f"Weather: {weather}")
            
            # Get time period for calendar
            time_period = get_time_period(now.hour, is_daytime)
            print(f"Time period: {time_period}")
            
            # Create output path
            output_wallpaper = os.path.join(temp_dir, f"wallpaper_{current_period}_with_calendar.png")
            
            # Create wallpaper with calendar
            create_wallpaper_with_calendar(
                base_wallpaper_path=base_wallpaper,
                output_path=output_wallpaper,
                month=now.month,
                day=now.day,
                dayname=now.strftime("%A"),
                weather=weather,
                time_period=time_period,
                calendar_position=(config['calendar_x'], config['calendar_y'])
            )
            
            # Set the wallpaper
            set_wallpaper(output_wallpaper)
            print(f"Wallpaper updated!")
            
            # Calculate next wake time
            # Get current time again to ensure accuracy
            now = datetime.now(tz)
            
            # Calculate next hourly update
            seconds_to_next_hour = config['update_interval']
            
            # Calculate time to next sunrise
            if now < sunrise:
                # Sunrise is later today
                seconds_to_sunrise = (sunrise - now).total_seconds()
            else:
                # Sunrise is tomorrow
                tomorrow = now.date() + timedelta(days=1)
                tomorrow_sunrise, _ = get_sun_times(config['latitude'], config['longitude'], config['timezone'])
                # Recalculate for tomorrow's date
                location = LocationInfo(latitude=config['latitude'], longitude=config['longitude'])
                s = sun(location.observer, date=tomorrow, tzinfo=tz)
                tomorrow_sunrise = s['sunrise']
                seconds_to_sunrise = (tomorrow_sunrise - now).total_seconds()
            
            # Calculate time to next sunset
            if now < sunset:
                # Sunset is later today
                seconds_to_sunset = (sunset - now).total_seconds()
            else:
                # Sunset is tomorrow
                tomorrow = now.date() + timedelta(days=1)
                location = LocationInfo(latitude=config['latitude'], longitude=config['longitude'])
                s = sun(location.observer, date=tomorrow, tzinfo=tz)
                tomorrow_sunset = s['sunset']
                seconds_to_sunset = (tomorrow_sunset - now).total_seconds()
            
            # Find the soonest event
            sleep_time = min(seconds_to_next_hour, seconds_to_sunrise, seconds_to_sunset)
            
            # Determine what event we're sleeping until
            if sleep_time == seconds_to_sunrise:
                next_event = "sunrise"
            elif sleep_time == seconds_to_sunset:
                next_event = "sunset"
            else:
                next_event = "hourly update"
            
            print(f"Next event: {next_event} in {int(sleep_time)} seconds ({int(sleep_time/60)} minutes)")
            time.sleep(max(1, sleep_time))  # Sleep at least 1 second to avoid tight loops
            
        except KeyboardInterrupt:
            print("\nStopping wallpaper changer...")
            sys.exit(0)
        except Exception as e:
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()
            print(f"Retrying in 60 seconds...")
            time.sleep(60)

if __name__ == "__main__":
    main()

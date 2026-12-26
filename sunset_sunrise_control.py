"""Decides whether it is day or night from live sunrise and sunset times."""
import time
from datetime import datetime, time as clock

import pytz
import requests

from config import (DEFAULT_SUNRISE, DEFAULT_SUNSET, LATITUDE, LONGITUDE,
                    SUN_RETRY_S, TIMEZONE)

LOCAL_TZ = pytz.timezone(TIMEZONE)


class SunriseSunsetController:
    """Keeps only the local clock time of sunrise and sunset.

    Those shift by a minute or two per day, so if the internet drops, yesterday's
    times still give the right answer today.
    """

    def __init__(self):
        self.sunrise = clock.fromisoformat(DEFAULT_SUNRISE)
        self.sunset = clock.fromisoformat(DEFAULT_SUNSET)
        self.last_update = None       # Date of the last successful fetch
        self._last_attempt = None
        self.fetch_sun_times()

    def fetch_sun_times(self):
        self._last_attempt = time.monotonic()
        url = (f"https://api.sunrise-sunset.org/json?lat={LATITUDE}"
               f"&lng={LONGITUDE}&formatted=0")
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            results = response.json()["results"]
            sunrise = self._to_local_clock(results["sunrise"])
            sunset = self._to_local_clock(results["sunset"])
        except (requests.exceptions.RequestException, KeyError, ValueError) as e:
            print(f"[SUN] Could not update, keeping {self.sunrise} / {self.sunset}: {e}")
            return False
        self.sunrise, self.sunset = sunrise, sunset
        self.last_update = datetime.now(LOCAL_TZ).date()
        print(f"[SUN] Sunrise {self.sunrise}, sunset {self.sunset}")
        return True

    @staticmethod
    def _to_local_clock(utc_text):
        return datetime.fromisoformat(utc_text).astimezone(LOCAL_TZ).time()

    def needs_update(self):
        if self.last_update == datetime.now(LOCAL_TZ).date():
            return False
        return time.monotonic() - self._last_attempt >= SUN_RETRY_S

    def is_daytime(self):
        return self.sunrise <= datetime.now(LOCAL_TZ).time() < self.sunset

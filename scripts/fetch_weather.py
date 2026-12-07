"""Fetch current weather from Open-Meteo (free, no key) and write weather.json for the TV page.

If anything fails, the old weather.json is left untouched.
"""
import datetime as dt
import json
import os
import urllib.request
from zoneinfo import ZoneInfo

# Change these two numbers to change the city (default: Belgrade).
LAT, LON = 44.8125, 20.4612
TZ = ZoneInfo("Europe/Belgrade")
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "weather.json")
URL = (
    "https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
    "&current=temperature_2m,weather_code"
    "&daily=weather_code,temperature_2m_max,temperature_2m_min"
    "&timezone=Europe%%2FBelgrade&past_days=7&forecast_days=10" % (LAT, LON)
)


def main():
    try:
        with urllib.request.urlopen(URL, timeout=30) as resp:
            d = json.load(resp)
        now = dt.datetime.now(TZ)
        day = d["daily"]
        idx = {t: i for i, t in enumerate(day["time"])}
        today = now.date()
        # Mon-Fri: this week. From Saturday on: show next week's forecast.
        wd = today.weekday()
        monday = today - dt.timedelta(days=wd) if wd < 5 else today + dt.timedelta(days=7 - wd)
        week = []
        for k in range(7):
            i = idx[(monday + dt.timedelta(days=k)).isoformat()]
            week.append({
                "code": int(day["weather_code"][i]),
                "min": round(day["temperature_2m_min"][i]),
                "max": round(day["temperature_2m_max"][i]),
            })
        t = idx[today.isoformat()]
        out = {
            "temp": round(d["current"]["temperature_2m"]),
            "code": int(d["current"]["weather_code"]),
            "min": round(day["temperature_2m_min"][t]),
            "max": round(day["temperature_2m_max"][t]),
            "week": week,
            "at": now.strftime("%Y-%m-%dT%H"),
        }
    except Exception as ex:  # keep the old file
        print("weather fetch failed:", type(ex).__name__)
        return
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f)
    print("weather saved")


if __name__ == "__main__":
    main()

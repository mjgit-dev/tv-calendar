"""Download the Google Calendar iCal feed and write events.json for the TV page.

The feed address comes from the CALENDAR_ICS environment variable (a GitHub secret).
It is never printed or saved.
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from zoneinfo import ZoneInfo

import icalendar
import recurring_ical_events

TZ = ZoneInfo("Europe/Belgrade")
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "events.json")


def main():
    url = os.environ.get("CALENDAR_ICS", "").strip()
    if not url:
        print("CALENDAR_ICS is not set yet, nothing to do")
        return
    with urllib.request.urlopen(url, timeout=60) as resp:
        raw = resp.read()
    cal = icalendar.Calendar.from_ical(raw)

    today = dt.datetime.now(TZ).date()
    start = today.replace(day=1) - dt.timedelta(days=7)
    end = today + dt.timedelta(days=150)

    found = set()
    for ev in recurring_ical_events.of(cal).between(start, end):
        if str(ev.get("STATUS", "")).upper() == "CANCELLED":
            continue
        name = str(ev.get("SUMMARY", "")).strip() or "(bez naslova)"
        info = " ".join(str(ev.get("LOCATION", "")).replace("\r", "").split("\n")).strip()
        info = ", ".join(p.strip() for p in info.split(",") if p.strip()) if info else ""
        s = ev["DTSTART"].dt
        e = ev["DTEND"].dt if "DTEND" in ev else None

        if isinstance(s, dt.datetime):
            if s.tzinfo is None:
                s = s.replace(tzinfo=TZ)
            s = s.astimezone(TZ)
            day = s.date()
            if not (start <= day <= end):
                continue
            end_txt = ""
            if isinstance(e, dt.datetime):
                if e.tzinfo is None:
                    e = e.replace(tzinfo=TZ)
                e = e.astimezone(TZ)
                if e != s:
                    end_txt = e.strftime("%H:%M")
            found.add((day.isoformat(), s.strftime("%H:%M"), end_txt, name, info))
        else:
            last = (e - dt.timedelta(days=1)) if isinstance(e, dt.date) and not isinstance(e, dt.datetime) else s
            day = s
            while day <= max(last, s):
                if start <= day <= end:
                    found.add((day.isoformat(), "All day", "", name, info))
                day += dt.timedelta(days=1)

    def order(item):
        d, t, _e, n, _i = item
        return (d, "00:00" if t == "All day" else t, n)

    events = []
    for d, t, e, n, i in sorted(found, key=order):
        item = {"date": d, "time": t, "name": n}
        if e:
            item["end"] = e
        if i:
            item["info"] = i
        events.append(item)

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"events": events}, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("wrote", len(events), "events")


if __name__ == "__main__":
    main()

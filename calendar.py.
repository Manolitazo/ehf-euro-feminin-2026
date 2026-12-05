
import hashlib
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup

URL = "https://history.eurohandball.com/ech/women/2026/round/4/001807"

ZONES = {
    "A": "Europe/Bucharest",
    "B": "Europe/Bucharest",
    "C": "Europe/Istanbul",
    "D": "Europe/Prague",
    "E": "Europe/Warsaw",
    "F": "Europe/Bratislava",
    "I": "Europe/Bucharest",
    "II": "Europe/Warsaw",
}

GROUPS = {
    "A": ["Slovenia", "Iceland", "Hungary", "Montenegro"],
    "B": ["Switzerland", "North Macedonia", "Norway", "Romania"],
    "C": ["Türkiye", "Greece", "Denmark", "Spain"],
    "D": ["Netherlands", "Croatia", "Austria", "Czechia"],
    "E": ["France", "Poland", "Faroe Islands", "Ukraine"],
    "F": ["Sweden", "Germany", "Slovakia", "Serbia"],
}

def zone_for(home, away):
    text = home + " " + away
    for group, teams in GROUPS.items():
        if any(team in text for team in teams):
            return ZONES[group]

    if re.search(r"[12]\./[ABC]", text):
        return ZONES["I"]

    return ZONES["II"]

def esc(value):
    return (value.replace("\\", "\\\\")
                 .replace(";", "\\;")
                 .replace(",", "\\,")
                 .replace("\n", "\\n"))

def main():
    response = requests.get(
        URL,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    events = []
    seen = set()

    for link in soup.find_all("a"):
        text = " ".join(link.stripped_strings)

        match = re.search(
            r"(?P<date>\d{2}\.\d{2}\.\d{4})"
            r"\s*(?P<time>\d{1,2}:\d{2})?"
            r"\s*(?P<home>.*?)\s+VS\s+"
            r"(?P<away>.*?)"
            r"(?=\s+\d{2}\.\d{2}\.\d{4}|$)",
            text,
            re.IGNORECASE
        )

        if not match:
            continue

        day = datetime.strptime(
            match.group("date"), "%d.%m.%Y"
        ).date()

        home = match.group("home").strip()
        away = re.sub(
            r"\s+\d+\s*:\s*\d+\s*$", "",
            match.group("away")
        ).strip()

        if not home or not away:
            continue

        key = f"{day}|{home}|{away}"
        if key in seen:
            continue
        seen.add(key)

        uid = hashlib.sha256(key.encode()).hexdigest()
        title = ("🇫🇷 " if "France" in key else "") + home + " - " + away

        event = [
            "BEGIN:VEVENT",
            f"UID:{uid}@ehf-euro-2026",
            f"DTSTAMP:{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}",
        ]

        clock = match.group("time")

        if clock:
            hour, minute = map(int, clock.split(":"))
            local = datetime(
                day.year, day.month, day.day,
                hour, minute,
                tzinfo=ZoneInfo(zone_for(home, away))
            )
            start = local.astimezone(timezone.utc)
            end = start + timedelta(minutes=90)
            event.extend([
                f"DTSTART:{start:%Y%m%dT%H%M%SZ}",
                f"DTEND:{end:%Y%m%dT%H%M%SZ}",
            ])
        else:
            event.extend([
                f"DTSTART;VALUE=DATE:{day:%Y%m%d}",
                f"DTEND;VALUE=DATE:{(day + timedelta(days=1)):%Y%m%d}",
            ])

        event.extend([
            f"SUMMARY:{esc(title)}",
            "DESCRIPTION:Women's EHF EURO 2026 - Source EHF",
            "BEGIN:VALARM",
            "TRIGGER:-PT15M",
            "ACTION:DISPLAY",
            "DESCRIPTION:Match dans 15 minutes",
            "END:VALARM",
            "END:VEVENT",
        ])

        events.append("\r\n".join(event))

    if len(events) < 10:
        raise RuntimeError(
            f"Seulement {len(events)} rencontres trouvées. "
            "Calendrier non publié."
        )

    calendar = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "CALSCALE:GREGORIAN",
        "PRODID:-//EHF EURO 2026//FR",
        *events,
        "END:VCALENDAR",
    ]

    Path("calendar.ics").write_text(
        "\r\n".join(calendar) + "\r\n",
        encoding="utf-8"
    )

    print(f"Calendrier créé : {len(events)} rencontres.")

if __name__ == "__main__":
    main()

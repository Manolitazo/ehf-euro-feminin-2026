
import re
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from pathlib import Path

URL = "https://history.eurohandball.com/ech/women/2026/round/1"

GROUPS = {
    "A": {"Hungary", "Montenegro", "Slovenia", "Iceland"},
    "B": {"Norway", "Romania", "Switzerland", "North Macedonia"},
    "C": {"Denmark", "Spain", "Türkiye", "Greece"},
    "D": {"Netherlands", "Czechia", "Austria", "Croatia"},
    "E": {"France", "Poland", "Faroe Islands", "Ukraine"},
    "F": {"Sweden", "Germany", "Slovakia", "Serbia"},
}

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

def get_zone(text):
    for group, teams in GROUPS.items():
        if any(team in text for team in teams):
            return ZONES[group]

    groups = re.findall(r"[12]\./([A-F])", text)
    if groups:
        return ZONES["I" if any(g in "ABC" for g in groups) else "II"]

    return "Europe/Warsaw"

def escape_ics(value):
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
        if " VS " not in text:
            continue

        date_match = re.search(r"(\d{2}\.\d{2}\.\d{4})", text)
        if not date_match:
            continue

        date_text = date_match.group(1)
        before_vs, after_vs = text.split(" VS ", 1)

        time_match = re.search(r"(\d{1,2}:\d{2})", before_vs)
        teams_text = before_vs[date_match.end():]
        if time_match:
            teams_text = before_vs[time_match.end():]

        home = teams_text.strip()
        away = re.sub(r"\s+\d+\s*:\s*\d+\s*$", "", after_vs).strip()
        if not home or not away:
            continue

        key = (date_text, home, away)
        if key in seen:
            continue
        seen.add(key)

        day = datetime.strptime(date_text, "%d.%m.%Y").date()
        tz = ZoneInfo(get_zone(home + " " + away))

        if time_match:
            hour, minute = map(int, time_match.group(1).split(":"))
            local_start = datetime(
                day.year, day.month, day.day,
                hour, minute, tzinfo=tz
            )
            start = local_start.astimezone(timezone.utc)
            end = start + timedelta(minutes=90)
            start_line = start.strftime("%Y%m%dT%H%M%SZ")
            end_line = end.strftime("%Y%m%dT%H%M%SZ")
            date_line = f"DTSTART:{start_line}\nDTEND:{end_line}"
        else:
            next_day = day + timedelta(days=1)
            date_line = (
                f"DTSTART;VALUE=DATE:{day:%Y%m%d}\n"
                f"DTEND;VALUE=DATE:{next_day:%Y%m%d}"
            )

        title = f"{'🇫🇷 ' if 'France' in home + away else ''}{home} - {away}"
        uid = str(abs(hash(key))) + "@ehf-euro-2026"

        events.append(
            "BEGIN:VEVENT\n"
            f"UID:{uid}\n"
            f"DTSTAMP:{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}\n"
            f"{date_line}\n"
            f"SUMMARY:{escape_ics(title)}\n"
            f"DESCRIPTION:{escape_ics('Women's EHF EURO 2026 - Source officielle EHF')}\n"
            "BEGIN:VALARM\n"
            "TRIGGER:-PT15M\n"
            "ACTION:DISPLAY\n"
            "DESCRIPTION:Match dans 15 minutes\n"
            "END:VALARM\n"
            "END:VEVENT"
        )

    if len(events) < 10:
        raise RuntimeError(
            f"Seulement {len(events)} matchs trouvés : "
            "le calendrier n'a pas été remplacé."
        )

    calendar = (
        "BEGIN:VCALENDAR\n"
        "VERSION:2.0\n"
        "PRODID:-//EHF EURO 2026//FR\n"
        "CALSCALE:GREGORIAN\n"
        "METHOD:PUBLISH\n"
        + "\n".join(events)
        + "\nEND:VCALENDAR\n"
    )

    Path("calendar.ics").write_text(calendar, encoding="utf-8")
    print(f"Calendrier créé : {len(events)} matchs.")

if __name__ == "__main__":
    main()

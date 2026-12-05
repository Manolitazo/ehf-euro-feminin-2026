
import json
import urllib.request
from pathlib import Path

URL = "https://ehfeuro.eurohandball.com/women/2026/matches/"

def main():
    request = urllib.request.Request(
        URL,
        headers={"User-Agent": "Mozilla/5.0"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        page = response.read().decode("utf-8", errors="replace")

    Path("ehf_source.html").write_text(page, encoding="utf-8")

    print("Page officielle récupérée.")
    print("Taille :", len(page), "caractères.")
    print("Prochaine étape : extraire les rencontres et générer calendar.ics.")

if __name__ == "__main__":
    main()

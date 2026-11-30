
import json
import os
import re
import hashlib
import feedparser
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

OUTPUT_FILE = "data/notices.json"

SOURCES = [
    {
        "category": "भर्ती नोटिफिकेशन",
        "url": "https://www.freejobalert.com/feed/",
    },
    {
        "category": "केंद्र सरकार योजनाएं",
        "url": "https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1",
    },
    {
        "category": "सरकारी परिणाम",
        "url": "https://www.freejobalert.com/feed/",
    },
]

KEYWORDS = {
    "भर्ती नोटिफिकेशन": ["recruitment", "vacancy", "jobs", "भर्ती"],
    "केंद्र सरकार योजनाएं": ["scheme", "yojana", "government", "योजना"],
    "सरकारी परिणाम": ["result", "merit list", "परिणाम"],
    "Admit Card": ["admit card", "hall ticket", "प्रवेश पत्र"],
    "Answer Key": ["answer key", "उत्तर कुंजी"],
}

def clean_text(value):
    return re.sub(r"<[^>]+>", "", str(value or "")).strip()

def get_category(title, default):
    text = title.lower()

    for category, words in KEYWORDS.items():
        if any(word in text for word in words):
            return category

    return default

def main():
    notices = []
    seen = set()

    for source in SOURCES:
        try:
            feed = feedparser.parse(source["url"])

            for entry in feed.entries:
                title = clean_text(entry.get("title"))
                link = entry.get("link", "")

                if not title or not link:
                    continue

                uid = hashlib.sha256(
                    link.encode("utf-8")
                ).hexdigest()

                if uid in seen:
                    continue

                seen.add(uid)

                published = entry.get("published", "")

                try:
                    published = parsedate_to_datetime(
                        published
                    ).isoformat()
                except Exception:
                    published = ""

                notices.append({
                    "id": uid[:16],
                    "title": title,
                    "category": get_category(
                        title, source["category"]
                    ),
                    "url": link,
                    "published": published,
                    "source": source["url"],
                })

        except Exception as error:
            print("Source error:", source["url"], error)

    notices.sort(
        key=lambda x: x["published"],
        reverse=True
    )

    os.makedirs("data", exist_ok=True)

    output = {
        "last_updated": datetime.now(
            timezone.utc
        ).isoformat(),
        "total": len(notices),
        "notices": notices[:200],
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            output,
            file,
            ensure_ascii=False,
            indent=2
        )

    print("Update complete:", len(notices), "notices")

if __name__ == "__main__":
    main()


import json
import os
import re
import hashlib
import html
import time
import feedparser
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

OUTPUT_FILE = "data/notices.json"
STATUS_FILE = "data/update_status.json"
MAX_NOTICES = 200

SOURCES = [
    {
        "name": "FreeJobAlert",
        "category": "भर्ती नोटिफिकेशन",
        "url": "https://www.freejobalert.com/feed/",
    },
    {
        "name": "PIB",
        "category": "केंद्र सरकार योजनाएं",
        "url": "https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1",
    },
]

KEYWORDS = {
    "Admit Card": [
        "admit card", "hall ticket", "call letter"
    ],
    "Answer Key": [
        "answer key", "उत्तर कुंजी"
    ],
    "सरकारी परिणाम": [
        "result", "merit list", "परिणाम"
    ],
    "भर्ती नोटिफिकेशन": [
        "recruitment", "vacancy", "vacancies",
        "notification", "jobs", "bharti", "भर्ती"
    ],
    "केंद्र सरकार योजनाएं": [
        "scheme", "yojana", "government scheme",
        "योजना", "प्रधानमंत्री"
    ],
}

def clean_text(value):
    value = html.unescape(str(value or ""))
    value = re.sub(r"<[^>]*>", " ", value)
    return re.sub(r"\s+", " ", value).strip()

def get_category(title, default):
    text = title.lower()

    for category, keywords in KEYWORDS.items():
        if any(word in text for word in keywords):
            return category

    return default

def get_date(entry):
    for field in ("published_parsed", "updated_parsed"):
        parsed = entry.get(field)

        if parsed:
            try:
                from calendar import timegm
                return datetime.fromtimestamp(
                    timegm(parsed),
                    timezone.utc
                ).isoformat()
            except Exception:
                pass

    return ""

def fetch_feed(source):
    request = Request(
        source["url"],
        headers={
            "User-Agent": "Mozilla/5.0 SURYA-Sarkari-Notice-Bot/1.0",
            "Accept": "application/rss+xml, application/xml, text/xml, */*"
        }
    )

    with urlopen(request, timeout=25) as response:
        if response.status != 200:
            raise Exception(f"HTTP Status: {response.status}")

        content = response.read()

    feed = feedparser.parse(content)

    if feed.bozo and not feed.entries:
        raise Exception(str(feed.bozo_exception))

    return feed

def load_old_notices():
    try:
        with open(OUTPUT_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
            return data.get("notices", [])
    except Exception:
        return []

def save_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)

    temp_path = path + ".tmp"

    with open(temp_path, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)

    os.replace(temp_path, path)

def main():
    notices = {}
    errors = []
    source_results = []

    old_notices = load_old_notices()

    print("SURYA LIVE NOTICE UPDATE STARTED")

    for source in SOURCES:
        try:
            feed = fetch_feed(source)
            count = 0

            print(
                source["name"],
                "HTTP/Feed entries:",
                len(feed.entries)
            )

            for entry in feed.entries:
                title = clean_text(entry.get("title"))
                link = str(entry.get("link", "")).strip()

                if not title or not link.startswith(("http://", "https://")):
                    continue

                uid = hashlib.sha256(
                    link.encode("utf-8")
                ).hexdigest()

                category = get_category(
                    title, source["category"]
                )

                notices[uid] = {
                    "id": uid[:16],
                    "title": title,
                    "category": category,
                    "url": link,
                    "published": get_date(entry),
                    "source": source["name"],
                }

                count += 1

            source_results.append({
                "source": source["name"],
                "status": "success",
                "entries": len(feed.entries),
                "notices": count
            })

            print(source["name"], "SUCCESS:", count)

        except Exception as error:
            errors.append({
                "source": source["name"],
                "error": str(error)
            })

            source_results.append({
                "source": source["name"],
                "status": "error",
                "error": str(error)
            })

            print("SOURCE ERROR:", source["name"], error)

        time.sleep(1)

    # Purane notices ko bhi rakhen, agar naya feed khaali ho.
    for notice in old_notices:
        link = str(notice.get("url", "")).strip()

        if link.startswith(("http://", "https://")):
            uid = hashlib.sha256(
                link.encode("utf-8")
            ).hexdigest()

            if uid not in notices:
                notices[uid] = notice

    notice_list = list(notices.values())

    notice_list.sort(
        key=lambda x: x.get("published", ""),
        reverse=True
    )

    # Sabhi sources fail hone par purani file overwrite nahi hogi.
    all_failed = (
        len(errors) == len(SOURCES)
    )

    now = datetime.now(timezone.utc).isoformat()

    status = {
        "last_checked": now,
        "status": "error" if all_failed else "success",
        "total": len(notice_list),
        "new_feed_errors": errors,
        "sources": source_results
    }

    save_json(STATUS_FILE, status)

    if all_failed:
        print("ALL SOURCES FAILED. Old notices preserved.")
        raise RuntimeError("All RSS sources failed. Check logs.")

    output = {
        "last_updated": now,
        "total": min(len(notice_list), MAX_NOTICES),
        "notices": notice_list[:MAX_NOTICES]
    }

    save_json(OUTPUT_FILE, output)

    print("================================")
    print("SURYA NOTICE UPDATE COMPLETE")
    print("TOTAL NOTICES:", output["total"])
    print("ERRORS:", len(errors))
    print("================================")

if __name__ == "__main__":
    main()

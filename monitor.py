import os
import re
import time
import json
import requests
from bs4 import BeautifulSoup

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

SITES = [
    ("Dogmastix", "https://" + "dogmastix.ru" + "/?p=7"),
    ("FreeMatchHub", "https://" + "freematchhub.ru" + "/bye%d1%81platniye-matchee/"),
    ("KapperMatch", "https://" + "kappermatch.ru" + "/bye%D1%81platniye-d%D0%BEg%D0%BEv%D0%BE%D1%80niye-matchee/")
]

DB_FILE = "seen_comments.json"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

def send_tg(text):
    api_url = "https://" + "dark-dream-0950.bakhirev-85.workers.dev" + f"/bot{TOKEN}/sendMessage"
    r = requests.post(api_url, data={"chat_id": CHAT_ID, "text": text, "disable_web_page_preview": True})
    print("Ответ Telegram:", r.status_code, r.text)

def load_seen():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    return None

def save_seen(seen_set):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(list(seen_set), f, ensure_ascii=False, indent=2)

def get_latest_page(url, soup):
    pages = []
    for a in soup.find_all("a", href=True):
        m = re.search(r"cpage=(\d+)", a["href"])
        if m:
            pages.append((int(m.group(1)), a["href"]))
    if pages:
        max_num, best_href = max(pages, key=lambda x: x[0])
        if best_href.startswith("/"):
            domain = "/".join(url.split("/")[:3])
            best_href = domain + best_href
        best_href = best_href.partition("#")[0]
        if best_href != url:
            r = requests.get(best_href, headers=HEADERS, timeout=20)
            r.encoding = "utf-8"
            return best_href, BeautifulSoup(r.text, "html.parser")
    return url, soup

def main():
    seen = load_seen()
    first_run = seen is None
    if first_run:
        seen = set()

    new_messages = []

    for site_name, url in SITES:
        try:
            resp = requests.get(url, headers=HEADERS, timeout=20)
            resp.encoding = "utf-8"
            soup = BeautifulSoup(resp.text, "html.parser")
            actual_url, soup = get_latest_page(url, soup)
            comments = soup.find_all(id=lambda x: x and x.startswith("comment-"))

            for c in comments:
                cid = f"{site_name}_{c.get('id')}"
                if cid not in seen:
                    seen.add(cid)
                    if not first_run:
                        author_el = c.find(class_=lambda x: x and ("fn" in x or "author" in x))
                        author = author_el.get_text(strip=True) if author_el else "Аноним"
                        text_el = c.find("p")
                        body = text_el.get_text(" ", strip=True) if text_el else c.get_text(" ", strip=True)[:500]
                        base_url = actual_url.partition("#")[0]
                        link = f"{base_url}#{c.get('id')}"
                        new_messages.append(f"🔔 Новый комментарий на {site_name}\n👤 Автор: {author}\n💬 {body[:800]}\n🔗 {link}")
        except Exception as e:
            print(f"Ошибка при проверке {site_name}: {e}")

    save_seen(seen)

    if first_run:
        send_tg(f"✅ Облачный монитор запущен! Взято под наблюдение комментариев: {len(seen)}. Проверка каждые 5 минут.")
    else:
        for msg in new_messages:
            send_tg(msg)
            time.sleep(1)

if __name__ == "__main__":
    main()


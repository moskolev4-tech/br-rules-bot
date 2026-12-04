import hashlib
import json
import os
import time
import urllib.parse

import requests
from bs4 import BeautifulSoup

RULES_FILE = "rules.json"
HASHES_FILE = "hashes.json"
LOG_FILE = "updates.log"
BASE = "https://forum.blackrussia.online"
TIMEOUT = 30

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
}

TOPICS = {
    "📜 Общие правила сервера": [
        ("Общие правила серверов", "/threads/Общие-правила-серверов.312571/"),
        ("Правила обращения в репорт", "/threads/Правила-обращения-в-репорт.185205/"),
    ],
    "🛡 Администрация": [
        ("Правила и обязанности администрации", "/threads/Правила-и-обязанности-администрации.313084/"),
    ],
    "👑 Лидеры": [
        ("Правила и обязанности лидера", "/threads/Правила-и-обязанности-лидера.202392/"),
    ],
    "🏅 Старший состав": [
        ("Yellow — правила лидера и старшего состава", "/threads/yellow-Правила-для-лидера-и-старшего-состава.16286176/"),
    ],
    "🎧 Агенты поддержки": [
        ("Правила и обязанности агентов поддержки", "/threads/Правила-и-обязанности-агентов-поддержки.6310504/"),
    ],
    "🏛 Гос. организации": [
        ("Общие правила гос. организаций", "/threads/Общие-правила-для-государственных-организаций.655011/"),
        ("Правила проведения облав", "/threads/Общие-правила-проведения-облав.7546030/"),
        ("Правила общения в рации департамента", "/threads/Правила-общения-в-рации-департамента-d.3353861/"),
        ("Правила переводов между организациями", "/threads/Правила-переводов-между-организациями.3353841/"),
        ("Федеральное постановление", "/threads/Федеральное-постановление.13116787/"),
    ],
    "🔫 Криминальные организации (ОПГ)": [
        ("Общие правила криминальных организаций", "/threads/Общие-правила-криминальных-организаций.3353981/"),
        ("Правила ограблений и похищений", "/threads/Правила-ограблений-и-похищений.29/"),
        ("Правила войны за бизнес", "/threads/Правила-войны-за-бизнес.3513350/"),
        ("Правила нападения на военную часть", "/threads/Правила-нападения-на-военную-часть.185332/"),
    ],
}

# Варианты разметки XenForo — перебираем по очереди, пока не найдём посты
SELECTORS = [
    ".bbWrapper",
    "article .message-body",
    ".message-body",
    ".messageText",
    "article",
]


def fetch_topic(path: str) -> str:
    url = BASE + urllib.parse.quote(path)
    r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")

    for sel in SELECTORS:
        nodes = soup.select(sel)
        if not nodes:
            continue
        texts = [n.get_text("\n", strip=True) for n in nodes]
        texts = [t for t in texts if len(t) > 40]
        if texts:
            return "\n\n".join(texts)

    # Ничего не нашли — печатаем диагностику, чтобы понять, что отдал форум
    title = soup.title.get_text(strip=True) if soup.title else "(заголовка нет)"
    visible = soup.get_text(" ", strip=True)[:200]
    raise ValueError(
        f"статус={r.status_code}, HTML={len(r.text)} симв., заголовок='{title}', начало текста: {visible!r}"
    )


def load_hashes() -> dict:
    if os.path.exists(HASHES_FILE):
        with open(HASHES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_hashes(hashes: dict) -> None:
    with open(HASHES_FILE, "w", encoding="utf-8") as f:
        json.dump(hashes, f, ensure_ascii=False)


def update_rules() -> list[str]:
    """Обновляет rules.json. Возвращает список названий изменившихся тем."""
    rules = {}
    if os.path.exists(RULES_FILE):
        with open(RULES_FILE, "r", encoding="utf-8") as f:
            rules = json.load(f)

    hashes = load_hashes()
    changed = []

    for cat, topics in TOPICS.items():
        cat_data = rules.setdefault(cat, {})
        for title, path in topics:
            try:
                text = fetch_topic(path)
            except Exception as e:
                print(f"[!] Тема «{title}»: {type(e).__name__}: {e}")
                continue

            h = hashlib.md5(text.encode("utf-8")).hexdigest()
            old = hashes.get(title)
            if old == h and title in cat_data:
                print(f"= Тема «{title}» — без изменений")
                continue

            cat_data[title] = {
                "text": text,
                "updated": "обновлено сейчас",
                "url": BASE + urllib.parse.quote(path),
            }
            hashes[title] = h
            changed.append(title)
            print(f"✓ Тема «{title}»: {len(text)} символов")
            time.sleep(2)

    with open(RULES_FILE, "w", encoding="utf-8") as f:
        json.dump(rules, f, ensure_ascii=False, indent=1)
    save_hashes(hashes)
    return changed


def log_changes(changed: list[str]) -> None:
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        if changed:
            f.write("Обновлены: " + ", ".join(changed) + "\n")


if __name__ == "__main__":
    changed = update_rules()
    log_changes(changed)
    print("Изменений нет." if not changed else "Обновлены: " + ", ".join(changed))

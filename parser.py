import hashlib
import json
import re
import time

import requests
from bs4 import BeautifulSoup

BASE = "https://forum.blackrussia.online/threads/"

# Структура: раздел меню -> список тем (название, ссылка)
CATEGORIES = {
    "📜 Общие правила сервера": [
        ("Общие правила серверов", BASE + "Общие-правила-серверов.312571/"),
        ("Правила обращения в репорт", BASE + "Правила-обращения-в-репорт.185205/"),
    ],
    "🛡 Администрация": [
        ("Правила и обязанности администрации", BASE + "Правила-и-обязанности-администрации.313084/"),
    ],
    "👑 Лидеры": [
        ("Правила и обязанности лидера", BASE + "Правила-и-обязанности-лидера.202392/"),
    ],
    "🏅 Старший состав": [
        ("Yellow | Правила для лидера и старшего состава",
         BASE + "yellow-Правила-для-лидера-и-старшего-состава.16286176/"),
    ],
    "🎧 Агенты поддержки": [
        ("Правила и обязанности агентов поддержки", BASE + "Правила-и-обязанности-агентов-поддержки.6310504/"),
    ],
    "🏛 Гос. организации": [
        ("Общие правила для гос. организаций", BASE + "Общие-правила-для-государственных-организаций.655011/"),
        ("Правила проведения облав", BASE + "Общие-правила-проведения-облав.7546030/"),
        ("Правила общения в рации департамента", BASE + "Правила-общения-в-рации-департамента-d.3353861/"),
        ("Правила переводов между организациями", BASE + "Правила-переводов-между-организациями.3353841/"),
        ("Федеральное постановление", BASE + "Федеральное-постановление.13116787/"),
    ],
    "🔫 Криминальные организации (ОПГ)": [
        ("Общие правила криминальных организаций", BASE + "Общие-правила-криминальных-организаций.3353981/"),
        ("Правила ограблений и похищений", BASE + "Правила-ограблений-и-похищений.29/"),
        ("Правила войны за бизнес", BASE + "Правила-войны-за-бизнес.3513350/"),
        ("Правила нападения на военную часть", BASE + "Правила-нападения-на-военную-часть.185332/"),
    ],
}

HEADERS = {"User-Agent": "Mozilla/5.0 (Android) RulesHelperBot/1.0"}
RULES_FILE = "rules.json"
CHANGES_FILE = "changes.log"


def fetch_topic(url: str) -> str | None:
    """Скачивает первый пост темы (там всегда актуальный текст правил)."""
    try:
        r = requests.get(url, headers=HEADERS, timeout=30)
        r.raise_for_status()
    except requests.RequestException as e:
        print(f"[!] Не удалось скачать {url}: {e}")
        return None

    soup = BeautifulSoup(r.text, "html.parser")
    post = soup.select_one("article .message-body")
    if not post:
        return None
    text = post.get_text("\n")
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def load_db() -> dict:
    try:
        with open(RULES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_db(db: dict) -> None:
    with open(RULES_FILE, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)


def update_rules() -> list[str]:
    """Обновляет rules.json. Возвращает список изменившихся тем."""
    db = load_db()
    changed = []

    for category, topics in CATEGORIES.items():
        db.setdefault(category, {})
        for title, url in topics:
            text = fetch_topic(url)
            if not text:
                continue
            new_hash = hashlib.sha256(text.encode()).hexdigest()
            old = db[category].get(title, {})
            if old.get("hash") != new_hash:
                db[category][title] = {
                    "text": text,
                    "hash": new_hash,
                    "updated": time.strftime("%d.%m.%Y %H:%M"),
                    "source": url,
                }
                changed.append(f"{category} → {title}")
                time.sleep(3)  # не дёргаем форум частыми запросами

    for category in list(db):
        if category not in CATEGORIES:
            del db[category]

    save_db(db)
    return changed


def log_changes(changed: list[str]) -> None:
    if not changed:
        return
    stamp = time.strftime("%d.%m.%Y %H:%M:%S")
    with open(CHANGES_FILE, "a", encoding="utf-8") as f:
        for item in changed:
            f.write(f"{stamp} — обновлено: {item}\n")


if __name__ == "__main__":
    changes = update_rules()
    log_changes(changes)
    if changes:
        print("Обновлены темы:", ", ".join(changes))
    else:
        print("Изменений нет.")

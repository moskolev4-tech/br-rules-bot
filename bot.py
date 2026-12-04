import asyncio
import json
import os

from aiogram import Bot, Dispatcher, F, types

# Токен берём из переменных окружения: BOT_TOKEN или TELEGRAM_BOT_TOKEN
TOKEN = os.environ.get("BOT_TOKEN") or os.environ.get("TELEGRAM_BOT_TOKEN")
if not TOKEN:
    raise SystemExit(
        "Нет токена! Задай переменную окружения TELEGRAM_BOT_TOKEN "
        "или создай файл .env со строкой BOT_TOKEN=твой_токен."
    )

RULES_FILE = "rules.json"
MAX_LEN = 3800
UPDATE_EVERY_HOURS = 3  # как часто бот сам проверяет форум

# Игроки пишут "дм", а в правилах это "DM". Маппинг русских сокращений.
SYNONYMS = {
    "дм": "dm",
    "дб": "db",
    "мг": "mg",
    "масс дм": "mass dm",
    "массдм": "mass dm",
    "пг": "pg",
    "рп": "rp",
    "оок": "ooc",
    "оос": "ooc",
    "ик": "ic",
    "тк": "tk",
    "пв": "pw",
}


def ensure_rules() -> None:
    """Если rules.json нет — качаем правила с форума прямо при старте."""
    if os.path.exists(RULES_FILE):
        return
    from parser import update_rules, log_changes
    print("rules.json не найден — скачиваем правила с форума...")
    changed = update_rules()
    log_changes(changed)
    print("Готово, скачаны темы:", len(changed))


def load_rules() -> dict:
    with open(RULES_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def build_index() -> list[dict]:
    """Индекс по абзацам: каждый пункт правил — отдельная запись для поиска."""
    entries = []
    for cat, topics in load_rules().items():
        for topic, data in topics.items():
            for para in data["text"].split("\n\n"):
                para = para.strip()
                if len(para) > 15:
                    entries.append({"cat": cat, "topic": topic, "text": para})
    return entries


ensure_rules()
INDEX = build_index()


def chunks(text: str, size: int) -> list[str]:
    return [text[i:i + size] for i in range(0, len(text), size)]


def cat_list() -> list[str]:
    return list(load_rules().keys())


def main_menu() -> types.InlineKeyboardMarkup:
    rows = [
        [types.InlineKeyboardButton(text=cat, callback_data=f"cat:{i}")]
        for i, cat in enumerate(cat_list())
    ]
    rows.append([types.InlineKeyboardButton(text="🔄 Обновить правила", callback_data="refresh")])
    return types.InlineKeyboardMarkup(inline_keyboard=rows)


def topic_menu(cat_idx: int) -> types.InlineKeyboardMarkup:
    topics = list(load_rules().values())[cat_idx]
    rows = [
        [types.InlineKeyboardButton(text=f"📄 {t}", callback_data=f"top:{cat_idx}:{j}")]
        for j, t in enumerate(topics)
    ]
    rows.append([types.InlineKeyboardButton(text="⬅ Назад", callback_data="menu")])
    return types.InlineKeyboardMarkup(inline_keyboard=rows)


async def send_long(message: types.Message, text: str) -> None:
    for part in chunks(text, MAX_LEN):
        await message.answer(part)


async def periodic_update() -> None:
    """Каждые UPDATE_EVERY_HOURS часов сам проверяет форум на изменения."""
    from parser import update_rules, log_changes
    global INDEX
    while True:
        await asyncio.sleep(UPDATE_EVERY_HOURS * 3600)
        try:
            changed = update_rules()
            log_changes(changed)
            INDEX = build_index()
            print("Автообновление:", ", ".join(changed) if changed else "без изменений")
        except Exception as e:
            print("[!] Ошибка автообновления:", e)


async def main() -> None:
    global INDEX
    bot = Bot(TOKEN)
    dp = Dispatcher()

    @dp.message(F.text == "/start")
    async def start(message: types.Message) -> None:
        await message.answer(
            "Это фанатский справочник правил Black Russia.\n\n"
            "Выбирай раздел в меню или просто напиши слово — например "
            "«дм» или «розыск» — и я покажу правило с наказанием 👇"
        )
        await message.answer("Главное меню:", reply_markup=main_menu())

    @dp.callback_query(F.data == "menu")
    async def back_to_menu(callback: types.CallbackQuery) -> None:
        await callback.message.answer("Главное меню:", reply_markup=main_menu())
        await callback.answer()

    @dp.callback_query(F.data.startswith("cat:"))
    async def open_category(callback: types.CallbackQuery) -> None:
        cat_idx = int(callback.data.split(":")[1])
        await callback.message.answer("Выбери тему:", reply_markup=topic_menu(cat_idx))
        await callback.answer()

    @dp.callback_query(F.data.startswith("top:"))
    async def open_topic(callback: types.CallbackQuery) -> None:
        _, cat_idx, topic_idx = callback.data.split(":")
        cat = cat_list()[int(cat_idx)]
        topic = list(load_rules()[cat])[int(topic_idx)]
        data = load_rules()[cat][topic]
        await send_long(callback.message, f"📌 {topic}\n\n{data['text']}")
        await callback.message.answer(
            f"Обновлено: {data['updated']}",
            reply_markup=types.InlineKeyboardMarkup(
                inline_keyboard=[[types.InlineKeyboardButton(text="⬅ Назад", callback_data=f"cat:{cat_idx}")]]
            ),
        )
        await callback.answer()

    # Поиск: любое обычное сообщение = поисковый запрос
    @dp.message(F.text & ~F.text.startswith("/"))
    async def search(message: types.Message) -> None:
        query = message.text.lower().strip()
        terms = [query]
        for ru, en in SYNONYMS.items():
            if ru in query:
                terms.append(en)

        results = [e for e in INDEX if any(t in e["text"].lower() for t in terms)]
        if not results:
            await message.answer(
                "Ничего не нашёл. Попробуй другое слово: дм, дб, розыск, облава, склад…"
            )
            return

        tail = "" if len(results) <= 10 else f"\n(и ещё {len(results) - 10} — уточни запрос)"
        await message.answer(f"🔎 Нашёл совпадений: {len(results)}{tail}")
        for e in results[:10]:
            await send_long(message, f"📌 {e['topic']} · {e['cat']}\n\n{e['text']}")

    @dp.callback_query(F.data == "refresh")
    async def refresh(callback: types.CallbackQuery) -> None:
        await callback.answer("Проверяю обновления…")
        from parser import update_rules, log_changes
        changed = update_rules()
        log_changes(changed)
        global INDEX
        INDEX = build_index()
        text = "Обновлены: " + ", ".join(changed) if changed else "Изменений нет."
        await callback.message.answer(text, reply_markup=main_menu())

    asyncio.create_task(periodic_update())
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

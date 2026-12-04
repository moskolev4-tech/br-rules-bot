import os

from aiogram import Bot, Dispatcher, F, types

TOKEN = os.environ.get("BOT_TOKEN") or os.environ.get("TELEGRAM_BOT_TOKEN")
if not TOKEN:
    raise SystemExit("Нет токена! Задай переменную окружения TELEGRAM_BOT_TOKEN.")

# Каталог тем: название, ссылка на официальный форум, ключевые слова для поиска
TOPICS = {
    "📜 Общие правила сервера": [
        ("Общие правила серверов",
         "https://forum.blackrussia.online/threads/Общие-правила-серверов.312571/",
         "дм dm дб db мг mg тк tk pg rp оос оок общий основной правила наказание капс флуд оскорбление чит читы макрос обман продажа валюты дальнобой"),
        ("Правила обращения в репорт",
         "https://forum.blackrussia.online/threads/Правила-обращения-в-репорт.185205/",
         "репорт репорт жб жалоба обращение оффтоп транслит"),
    ],
    "🛡 Администрация": [
        ("Правила и обязанности администрации",
         "https://forum.blackrussia.online/threads/Правила-и-обязанности-администрации.313084/",
         "админ админы модератор наказание бан мут варн обязанности администратора"),
    ],
    "👑 Лидеры": [
        ("Правила и обязанности лидера",
         "https://forum.blackrussia.online/threads/Правила-и-обязанности-лидера.202392/",
         "лидер лидеры фракция организация руководство семья склад"),
    ],
    "🏅 Старший состав": [
        ("Yellow — правила лидера и старшего состава",
         "https://forum.blackrussia.online/threads/yellow-Правила-для-лидера-и-старшего-состава.16286176/",
         "yellow желтые зам заместители старший состав"),
    ],
    "🎧 Агенты поддержки": [
        ("Правила и обязанности агентов поддержки",
         "https://forum.blackrussia.online/threads/Правила-и-обязанности-агентов-поддержки.6310504/",
         "агент агенты поддержка хелпер хелперы"),
    ],
    "🏛 Гос. организации": [
        ("Общие правила гос. организаций",
         "https://forum.blackrussia.online/threads/Общие-правила-для-государственных-организаций.655011/",
         "гос лспд фд пд армия мэрия больница розыск склад форма"),
        ("Правила проведения облав",
         "https://forum.blackrussia.online/threads/Общие-правила-проведения-облав.7546030/",
         "облава облавы наряд спецназ рейд"),
        ("Правила общения в рации департамента",
         "https://forum.blackrussia.online/threads/Правила-общения-в-рации-департамента-d.3353861/",
         "рация департамент рц связь фд волна"),
        ("Правила переводов между организациями",
         "https://forum.blackrussia.online/threads/Правила-переводов-между-организациями.3353841/",
         "перевод переводы переход переводчик"),
        ("Федеральное постановление",
         "https://forum.blackrussia.online/threads/Федеральное-постановление.13116787/",
         "федеральное постановление законы указ"),
    ],
    "🔫 Криминальные организации (ОПГ)": [
        ("Общие правила криминальных организаций",
         "https://forum.blackrussia.online/threads/Общие-правила-криминальных-организаций.3353981/",
         "опг мафия криминал банды капт капты территория"),
        ("Правила ограблений и похищений",
         "https://forum.blackrussia.online/threads/Правила-ограблений-и-похищений.29/",
         "ограбление ограбления похищение захват людей банк ломбард"),
        ("Правила войны за бизнес",
         "https://forum.blackrussia.online/threads/Правила-войны-за-бизнес.3513350/",
         "война за бизнес вфб бизнесы захват бизнеса"),
        ("Правила нападения на военную часть",
         "https://forum.blackrussia.online/threads/Правила-нападения-на-военную-часть.185332/",
         "военка военная часть склад оружия вч нападение"),
    ],
}

# Жаргон -> ключевые слова в каталоге
SYNONYMS = {
    "дм": "дм", "дб": "дб", "мг": "мг", "тк": "тк", "оос": "оос",
    "оок": "оок", "рп": "rp", "жб": "жалоба", "вфб": "вфб", "вч": "военная",
}


def topic_list(cat: str) -> list:
    return TOPICS[cat]


def all_topics() -> list:
    return [(cat, t) for cat, items in TOPICS.items() for t in items]


def main_menu() -> types.InlineKeyboardMarkup:
    rows = [
        [types.InlineKeyboardButton(text=cat, callback_data=f"cat:{i}")]
        for i, cat in enumerate(TOPICS)
    ]
    return types.InlineKeyboardMarkup(inline_keyboard=rows)


def topic_menu(cat: str) -> types.InlineKeyboardMarkup:
    rows = [
        [types.InlineKeyboardButton(text=f"📄 {t[0]}", callback_data=f"top:{cat}:{i}")]
        for i, t in enumerate(topic_list(cat))
    ]
    rows.append([types.InlineKeyboardButton(text="⬅ Назад", callback_data="menu")])
    return types.InlineKeyboardMarkup(inline_keyboard=rows)


def cat_by_index(i: int) -> str:
    return list(TOPICS.keys())[i]


async def main() -> None:
    bot = Bot(TOKEN)
    dp = Dispatcher()

    @dp.message(F.text == "/start")
    async def start(message: types.Message) -> None:
        await message.answer(
            "Это фанатский справочник правил Black Russia.\n\n"
            "Выбирай раздел в меню или просто напиши слово — например "
            "«дм», «облава» или «рация» — и я найду нужную тему 👇"
        )
        await message.answer("Главное меню:", reply_markup=main_menu())

    @dp.message(F.text == "/menu")
    async def menu_cmd(message: types.Message) -> None:
        await message.answer("Главное меню:", reply_markup=main_menu())

    @dp.callback_query(F.data == "menu")
    async def back_to_menu(callback: types.CallbackQuery) -> None:
        await callback.message.answer("Главное меню:", reply_markup=main_menu())
        await callback.answer()

    @dp.callback_query(F.data.startswith("cat:"))
    async def open_category(callback: types.CallbackQuery) -> None:
        cat = cat_by_index(int(callback.data.split(":")[1]))
        await callback.message.answer(cat, reply_markup=topic_menu(cat))
        await callback.answer()

    @dp.callback_query(F.data.startswith("top:"))
    async def open_topic(callback: types.CallbackQuery) -> None:
        _, cat, idx = callback.data.split(":")
        title, url, _ = topic_list(cat)[int(idx)]
        await callback.message.answer(
            f"📌 {title}",
            reply_markup=types.InlineKeyboardMarkup(inline_keyboard=[
                [types.InlineKeyboardButton(text="📖 Открыть на форуме", url=url)],
                [types.InlineKeyboardButton(text="⬅ Назад", callback_data=f"cat:{list(TOPICS).index(cat)}")],
            ]),
        )
        await callback.answer()

    @dp.message(F.text & ~F.text.startswith("/"))
    async def search(message: types.Message) -> None:
        query = message.text.lower().strip()
        terms = {query}
        for slang, canon in SYNONYMS.items():
            if slang in query:
                terms.add(canon)

        found = []
        for cat, (title, url, keys) in all_topics():
            hay = (title + " " + keys).lower()
            if any(t in hay for t in terms):
                found.append((cat, title, url))

        if not found:
            await message.answer(
                "Ничего не нашёл. Попробуй другое слово: дм, дб, облава, склад, рация…"
            )
            return

        await message.answer(f"🔎 Нашёл тем: {len(found)}")
        for cat, title, url in found:
            await message.answer(
                f"📌 {title} · {cat}",
                reply_markup=types.InlineKeyboardMarkup(inline_keyboard=[
                    [types.InlineKeyboardButton(text="📖 Открыть на форуме", url=url)],
                ]),
            )

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

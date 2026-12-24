import asyncio
import json
import logging
import os
from datetime import datetime, date
from zoneinfo import ZoneInfo

import aiosqlite
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
TIMEZONE = ZoneInfo(os.getenv("TIMEZONE", "Europe/Kyiv"))
SEND_HOUR = int(os.getenv("SEND_HOUR", "9"))
DB_PATH = os.getenv("DB_PATH", "december_together.sqlite3")
TASKS_PATH = os.getenv("TASKS_PATH", "tasks.json")

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("december-together")

if not BOT_TOKEN:
    raise RuntimeError("Не вказано BOT_TOKEN. Додайте токен у файл .env.")

with open(TASKS_PATH, "r", encoding="utf-8") as f:
    TASKS = json.load(f)

bot = Bot(BOT_TOKEN)
dp = Dispatcher()


def today_local() -> date:
    return datetime.now(TIMEZONE).date()


def advent_day():
    """Повертає номер дня адвенту лише протягом грудня."""
    today = today_local()
    if today.month == 12 and 1 <= today.day <= 31:
        return today.day
    return None


def task_for_day(day: int):
    return next((t for t in TASKS if t["day"] == day), None)


def date_key(day: int) -> str:
    return f"{today_local().year}-12-{day:02d}"


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS sent_days (
                day TEXT PRIMARY KEY,
                message_id INTEGER
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS completions (
                day TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                user_name TEXT NOT NULL,
                completed_at TEXT NOT NULL,
                PRIMARY KEY(day, user_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS photos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                day TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                user_name TEXT NOT NULL,
                file_id TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        await db.commit()


async def get_setting(key: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT value FROM settings WHERE key = ?", (key,))
        row = await cur.fetchone()
        return row[0] if row else None


async def set_setting(key: str, value: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO settings(key, value) VALUES(?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, value),
        )
        await db.commit()


def display_name(user):
    return user.full_name or user.username or str(user.id)


def intro_keyboard(day: int):
    kb = InlineKeyboardBuilder()
    kb.button(text="🎁 Відкрити подарунок", callback_data=f"open:{day}")
    return kb.as_markup()


def task_keyboard(day: int):
    kb = InlineKeyboardBuilder()
    kb.button(text="☑️ Виконано", callback_data=f"done:{day}")
    kb.button(text="📊 Прогрес родини", callback_data="progress")
    kb.adjust(1)
    return kb.as_markup()


def intro_text(task):
    return (
        f"🎄 <b>DECEMBER TOGETHER</b>\n"
        f"<i>День {task['day']} із 31</i>\n\n"
        f"Здається, сьогодні на нас чекає дещо особливе...\n"
        f"Подарунок дня вже підготовлено. Відкриваємо? 🎁"
    )


def full_task_text(task):
    extra = f"\n\n✨ <i>Додаткова умова:</i> {task['extra']}" if task.get("extra") else ""
    return (
        f"{task['emoji']} <b>{task['title']}</b>\n\n"
        f"{task['description']}{extra}\n\n"
        f"<i>Головне — провести цей день разом. Якщо сьогодні не виходить, нічого страшного.</i>"
    )


def advent_unavailable_text():
    today = today_local()
    if today < date(today.year, 12, 1):
        return "🎄 Наш адвент-календар відкриється 1 грудня! Поки що можна готуватися до свят і чекати на перший подарунок. 🎁"
    return "✨ Адвент-календар цього року вже завершився. Дякуємо за спільні спогади! До зустрічі наступного грудня. ❤️"


async def publish_task(day: int, force: bool = False):
    task = task_for_day(day)
    if not task:
        return "Завдання для цієї дати не знайдено."

    chat_id = await get_setting("family_chat_id")
    if not chat_id:
        return "Спочатку додайте бота до сімейної групи та виконайте там команду /bind."

    key = date_key(day)
    if not force:
        async with aiosqlite.connect(DB_PATH) as db:
            cur = await db.execute("SELECT 1 FROM sent_days WHERE day = ?", (key,))
            if await cur.fetchone():
                return "Завдання на сьогодні вже опубліковано."

    msg = await bot.send_message(
        int(chat_id), intro_text(task), reply_markup=intro_keyboard(day), parse_mode="HTML"
    )
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR REPLACE INTO sent_days(day, message_id) VALUES(?, ?)",
            (key, msg.message_id),
        )
        await db.commit()
    return "Завдання опубліковано! 🎁"


@dp.message(Command("start"))
async def start_cmd(message: Message):
    await message.answer(
        "🎄 <b>Ласкаво просимо до December Together!</b>\n\n"
        "Це наш сімейний адвент-календар: щодня у грудні на вас чекатиме нове маленьке завдання та ще один спільний спогад.\n\n"
        "Додайте мене до сімейної групи, а потім адміністратор має виконати там команду /bind.",
        parse_mode="HTML",
    )


@dp.message(Command("bind"))
async def bind_cmd(message: Message):
    if not message.from_user or message.from_user.id != ADMIN_ID:
        await message.reply("Ця команда доступна лише адміністратору бота.")
        return
    if message.chat.type not in ("group", "supergroup"):
        await message.reply("Виконайте /bind саме в сімейній групі.")
        return
    await set_setting("family_chat_id", str(message.chat.id))
    await message.reply("🎄 Сімейний чат підключено! Тепер можна готуватися до адвенту.")


@dp.message(Command("today"))
async def today_cmd(message: Message):
    day = advent_day()
    if day is None:
        await message.answer(advent_unavailable_text())
        return
    task = task_for_day(day)
    if not task:
        await message.answer("Завдання на сьогодні не знайдено. Перевірте файл tasks.json.")
        return
    await message.answer(intro_text(task), reply_markup=intro_keyboard(day), parse_mode="HTML")


@dp.message(Command("calendar"))
async def calendar_cmd(message: Message):
    lines = ["📅 <b>Наш грудневий календар</b>\n"]
    for task in TASKS:
        lines.append(f"{task['day']:02d} грудня — {task['emoji']} {task['title']}")
    await message.answer("\n".join(lines), parse_mode="HTML")


@dp.message(Command("progress"))
async def progress_cmd(message: Message):
    await send_progress(message.chat.id)


async def send_progress(chat_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT COUNT(DISTINCT day) FROM completions")
        completed_days = (await cur.fetchone())[0]
        cur = await db.execute(
            "SELECT user_name, COUNT(*) FROM completions GROUP BY user_id ORDER BY COUNT(*) DESC"
        )
        people = await cur.fetchall()
        cur = await db.execute("SELECT COUNT(*) FROM photos")
        photos = (await cur.fetchone())[0]

    lines = [
        "📊 <b>Прогрес родини</b>",
        f"Виконано сімейних завдань: <b>{completed_days} / 31</b>",
        f"Збережено фотографій: <b>{photos}</b>",
        "",
        "<b>Учасники:</b>",
    ]
    if people:
        lines.extend([f"• {name}: {count}" for name, count in people])
    else:
        lines.append("Поки ніхто не відзначив виконання завдання. Перший спогад ще попереду! 🎁")
    await bot.send_message(chat_id, "\n".join(lines), parse_mode="HTML")


@dp.message(Command("sendtoday"))
async def sendtoday_cmd(message: Message):
    if not message.from_user or message.from_user.id != ADMIN_ID:
        await message.reply("Ця команда доступна лише адміністратору бота.")
        return
    day = advent_day()
    if day is None:
        await message.reply(advent_unavailable_text())
        return
    result = await publish_task(day, force=True)
    await message.reply(result)

@dp.message(Command("announce"))
async def announce_cmd(message: Message):
    if not message.from_user or message.from_user.id != ADMIN_ID:
        await message.reply("Ця команда доступна лише адміністратору.")
        return

    if message.chat.type != "private":
        await message.reply("Напиши цю команду мені в особисті повідомлення.")
        return

    text = message.text.partition(" ")[2].strip()

    if not text:
        await message.reply(
            "Напиши текст оголошення після команди.\n\n"
            "Приклад:\n"
            "/announce Завтра дивимося новорічний фільм 🎄"
        )
        return

    chat_id = await get_setting("family_chat_id")

    if not chat_id:
        await message.reply("Сімейний чат ще не підключено.")
        return

    await bot.send_message(
    chat_id=int(chat_id),
    text=f"📢 ОГОЛОШЕННЯ\n\n{text}"
    )

    await message.reply("✅ Оголошення відправлено в сімейний чат!")

@dp.message(Command("send"))
async def send_cmd(message: Message):
    if not message.from_user or message.from_user.id != ADMIN_ID:
        await message.reply("Ця команда доступна лише адміністратору.")
        return

    if message.chat.type != "private":
        await message.reply("Напиши цю команду мені в особисті повідомлення.")
        return

    text = message.text.partition(" ")[2].strip()

    if not text:
        await message.reply(
            "Напиши текст після команди.\n\n"
            "Приклад:\n"
            "/send Привіт усім! 🎄"
        )
        return

    chat_id = await get_setting("family_chat_id")

    if not chat_id:
        await message.reply("Сімейний чат ще не підключено.")
        return

    await bot.send_message(
        chat_id=int(chat_id),
        text=text
    )

    await message.reply("✅ Повідомлення відправлено!")

@dp.callback_query(F.data.startswith("open:"))
async def open_task(callback: CallbackQuery):
    day = int(callback.data.split(":")[1])
    task = task_for_day(day)
    if not task:
        await callback.answer("Завдання не знайдено.", show_alert=True)
        return
    await callback.message.edit_text(
        full_task_text(task), reply_markup=task_keyboard(day), parse_mode="HTML"
    )
    await callback.answer("Подарунок відкрито! 🎁")


@dp.callback_query(F.data.startswith("done:"))
async def done_task(callback: CallbackQuery):
    day = int(callback.data.split(":")[1])
    user = callback.from_user
    name = display_name(user)
    stamp = datetime.now(TIMEZONE).isoformat(timespec="seconds")
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO completions(day, user_id, user_name, completed_at) VALUES(?, ?, ?, ?)",
            (date_key(day), user.id, name, stamp),
        )
        await db.commit()
    await callback.answer("Чудово! Завдання зараховано ☑️", show_alert=True)


@dp.callback_query(F.data == "progress")
async def progress_button(callback: CallbackQuery):
    await send_progress(callback.message.chat.id)
    await callback.answer()


@dp.message(F.photo)
async def save_photo(message: Message):
    if not message.from_user or message.chat.type not in ("group", "supergroup"):
        return
    chat_id = await get_setting("family_chat_id")
    day = advent_day()
    if not chat_id or str(message.chat.id) != chat_id:
        return
    if day is None:
        await message.reply("📸 Тестове фото отримано! З 1 грудня фотографії зберігатимуться до сімейної колекції.")
        return
    file_id = message.photo[-1].file_id
    stamp = datetime.now(TIMEZONE).isoformat(timespec="seconds")
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO photos(day, user_id, user_name, file_id, created_at) VALUES(?, ?, ?, ?, ?)",
            (date_key(day), message.from_user.id, display_name(message.from_user), file_id, stamp),
        )
        await db.commit()
    await message.reply("📸 Світлину збережено до сімейної колекції грудня!")


async def scheduler():
    while True:
        now = datetime.now(TIMEZONE)
        if now.month == 12 and 1 <= now.day <= 31 and now.hour == SEND_HOUR and now.minute == 0:
            result = await publish_task(now.day)
            log.info("Щоденна публікація: %s", result)
            await asyncio.sleep(61)
        else:
            await asyncio.sleep(15)


async def main():
    await init_db()
    asyncio.create_task(scheduler())
    log.info("December Together запущено.")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

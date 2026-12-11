import asyncio
import html
import json
import os
import random
import sqlite3
from pathlib import Path

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

BASE = Path(__file__).parent
DATA = json.loads((BASE / "data" / "questions.json").read_text(encoding="utf-8"))
PUNKTS = {p["id"]: p for p in DATA["punkts"]}
LETTERS = "ABCD"

# ---------- progress (SQLite) ----------
db = sqlite3.connect(BASE / "progress.db")
db.execute("CREATE TABLE IF NOT EXISTS memo (user_id INTEGER, punkt INTEGER, q INTEGER, PRIMARY KEY (user_id, punkt, q))")
db.commit()


def memorized(uid: int, punkt: int) -> set[int]:
    rows = db.execute("SELECT q FROM memo WHERE user_id=? AND punkt=?", (uid, punkt)).fetchall()
    return {r[0] for r in rows}


def mark(uid: int, punkt: int, q: int):
    db.execute("INSERT OR IGNORE INTO memo VALUES (?,?,?)", (uid, punkt, q))
    db.commit()


# ---------- quiz sessions (xotirada) ----------
quiz: dict[int, dict] = {}

dp = Dispatcher()


def bar(done: int, total: int, n: int = 10) -> str:
    f = round(n * done / total) if total else 0
    return "█" * f + "░" * (n - f)


# ---------- 1-ekran: 17 ta punkt ----------
def home_kb() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for pid, p in PUNKTS.items():
        b.button(text=f"{p['title']} · {len(p['questions'])} test", callback_data=f"p:{pid}")
    b.adjust(2)
    return b.as_markup()


HOME_TEXT = f"📚 <b>{len(PUNKTS)} ta punkt</b>\nPunktni tanlang:"


@dp.message(Command("start", "menu"))
async def start(m: Message):
    await m.answer(HOME_TEXT, reply_markup=home_kb(), parse_mode="HTML")


@dp.callback_query(F.data == "home")
async def home(c: CallbackQuery):
    await c.message.edit_text(HOME_TEXT, reply_markup=home_kb(), parse_mode="HTML")
    await c.answer()


# ---------- 2-ekran: punkt ichida ----------
@dp.callback_query(F.data.startswith("p:"))
async def punkt_menu(c: CallbackQuery):
    pid = int(c.data.split(":")[1])
    p = PUNKTS[pid]
    n = len(p["questions"])
    b = InlineKeyboardBuilder()
    b.button(text=f"1. Test yodlash · {n} ta", callback_data=f"l:{pid}")
    b.button(text=f"2. Test ishlash · {n} ta", callback_data=f"qz:{pid}")
    b.button(text="⬅️ Orqaga", callback_data="home")
    b.adjust(1)
    await c.message.edit_text(f"<b>{p['title']}</b>", reply_markup=b.as_markup(), parse_mode="HTML")
    await c.answer()


# ---------- 3-ekran: yodlash (progress paneli) ----------
async def show_grid(c: CallbackQuery, pid: int):
    p = PUNKTS[pid]
    n = len(p["questions"])
    done = memorized(c.from_user.id, pid)
    b = InlineKeyboardBuilder()
    for i in range(n):
        b.button(text=("✅" if i in done else str(i + 1)), callback_data=f"s:{pid}:{i}")
    b.adjust(5)
    nxt = next((i for i in range(n) if i not in done), 0)
    b.row(InlineKeyboardButton(text="Yodlashni davom ettirish", callback_data=f"s:{pid}:{nxt}"))
    b.row(InlineKeyboardButton(text="Quiz testni boshlash", callback_data=f"qz:{pid}"))
    b.row(InlineKeyboardButton(text="⬅️ Orqaga", callback_data=f"p:{pid}"))
    text = f"<b>{p['title']} — {n} ta test</b>\nYodlandi: {len(done)} / {n}\n{bar(len(done), n)}"
    await c.message.edit_text(text, reply_markup=b.as_markup(), parse_mode="HTML")


@dp.callback_query(F.data.startswith("l:"))
async def grid(c: CallbackQuery):
    await show_grid(c, int(c.data.split(":")[1]))
    await c.answer()


@dp.callback_query(F.data.startswith("s:"))
async def study_card(c: CallbackQuery):
    _, pid, i = c.data.split(":")
    pid, i = int(pid), int(i)
    p = PUNKTS[pid]
    n = len(p["questions"])
    q = p["questions"][i]
    done = memorized(c.from_user.id, pid)
    text = (
        f"<b>Yodlash: {i + 1} / {n}</b>\n{bar(len(done), n)}\n\n"
        f"{q['q']}\n\n"
        f"✅ <b>To'g'ri javob:</b> {q['options'][q['answer']]}"
    )
    if q.get("explain"):
        text += f"\n\n💡 <i>{q['explain']}</i>"
    b = InlineKeyboardBuilder()
    b.button(text="Yodladim", callback_data=f"d:{pid}:{i}")
    b.button(text="Yana takrorlash", callback_data=f"r:{pid}:{i}")
    b.button(text="📋 Ro'yxat", callback_data=f"l:{pid}")
    b.adjust(1)
    await c.message.edit_text(text, reply_markup=b.as_markup(), parse_mode="HTML")
    await c.answer()


async def next_card(c: CallbackQuery, pid: int, i: int):
    n = len(PUNKTS[pid]["questions"])
    done = memorized(c.from_user.id, pid)
    if len(done) == n:
        await c.answer("🎉 Hammasi yodlandi!", show_alert=True)
        return await show_grid(c, pid)
    j = (i + 1) % n
    while j in done:
        j = (j + 1) % n
    c.data = f"s:{pid}:{j}"
    await study_card(c)


@dp.callback_query(F.data.startswith("d:"))
async def memorised(c: CallbackQuery):
    _, pid, i = c.data.split(":")
    mark(c.from_user.id, int(pid), int(i))
    await next_card(c, int(pid), int(i))


@dp.callback_query(F.data.startswith("r:"))
async def repeat(c: CallbackQuery):
    _, pid, i = c.data.split(":")
    await next_card(c, int(pid), int(i))


# ---------- 4-ekran: quiz ----------
@dp.callback_query(F.data.startswith("qz:"))
async def quiz_start(c: CallbackQuery):
    pid = int(c.data.split(":")[1])
    order = list(range(len(PUNKTS[pid]["questions"])))
    random.shuffle(order)
    quiz[c.from_user.id] = {"pid": pid, "order": order, "pos": 0, "ok": 0, "bad": [], "opts": [], "answered": False}
    await send_question(c)
    await c.answer()


async def send_question(c: CallbackQuery):
    s = quiz[c.from_user.id]
    n = len(s["order"])
    q = PUNKTS[s["pid"]]["questions"][s["order"][s["pos"]]]
    opts = list(enumerate(q["options"]))
    random.shuffle(opts)
    s["opts"] = [o[0] for o in opts]  # original indekslar, ko'rsatilgan tartibda
    s["answered"] = False
    lines = [f"<b>Quiz: {s['pos'] + 1} / {n}</b>", bar(s["pos"], n), "", q["q"], ""]
    b = InlineKeyboardBuilder()
    for k, (_, text) in enumerate(opts):
        b.button(text=f"{LETTERS[k]}) {text}", callback_data=f"a:{k}")
    b.adjust(1)
    lines.append(f"To'g'ri: {s['ok']} · Xato: {len(s['bad'])}")
    await c.message.edit_text("\n".join(lines), reply_markup=b.as_markup(), parse_mode="HTML")


@dp.callback_query(F.data.startswith("a:"))
async def answer(c: CallbackQuery):
    s = quiz.get(c.from_user.id)
    if not s or s["answered"]:
        return await c.answer()
    s["answered"] = True
    k = int(c.data.split(":")[1])
    n = len(s["order"])
    qi = s["order"][s["pos"]]
    q = PUNKTS[s["pid"]]["questions"][qi]
    right = s["opts"][k] == q["answer"]
    if right:
        s["ok"] += 1
    else:
        s["bad"].append(qi + 1)
    b = InlineKeyboardBuilder()
    for j, orig in enumerate(s["opts"]):
        mark_ = "✅ " if orig == q["answer"] else ("❌ " if j == k else "")
        b.button(text=f"{mark_}{LETTERS[j]}) {q['options'][orig]}", callback_data="noop")
    b.adjust(1)
    last = s["pos"] + 1 >= n
    b.row(InlineKeyboardButton(text="Natijani ko'rish" if last else "Keyingi savol", callback_data="nx"))
    head = "✅ To'g'ri!" if right else "❌ Xato!"
    text = (f"<b>Quiz: {s['pos'] + 1} / {n}</b>\n{bar(s['pos'] + 1, n)}\n\n{q['q']}\n\n{head}\n"
            f"To'g'ri: {s['ok']} · Xato: {len(s['bad'])}")
    if q.get("explain"):
        text += f"\n\n💡 <i>{q['explain']}</i>"
    await c.message.edit_text(text, reply_markup=b.as_markup(), parse_mode="HTML")
    await c.answer()


@dp.callback_query(F.data == "noop")
async def noop(c: CallbackQuery):
    await c.answer()


@dp.callback_query(F.data == "nx")
async def next_q(c: CallbackQuery):
    s = quiz.get(c.from_user.id)
    if not s:
        return await c.answer("Quiz topilmadi. /start bosing.", show_alert=True)
    s["pos"] += 1
    if s["pos"] < len(s["order"]):
        await send_question(c)
    else:
        n = len(s["order"])
        pct = round(100 * s["ok"] / n)
        text = f"🏁 <b>Quiz tugadi — {PUNKTS[s['pid']]['title']}</b>\n\nTo'g'ri: {s['ok']} / {n} ({pct}%)\nXato: {len(s['bad'])}"
        if s["bad"]:
            text += "\n\nXato qilingan savollar: " + ", ".join(map(str, sorted(s["bad"])))
        b = InlineKeyboardBuilder()
        b.button(text="🔁 Qayta ishlash", callback_data=f"qz:{s['pid']}")
        b.button(text="📖 Yodlashga qaytish", callback_data=f"l:{s['pid']}")
        b.button(text="🏠 Bosh menyu", callback_data="home")
        b.adjust(1)
        await c.message.edit_text(text, reply_markup=b.as_markup(), parse_mode="HTML")
    await c.answer()


async def main():
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise SystemExit("BOT_TOKEN topilmadi. .env.example ga qarang.")
    await dp.start_polling(Bot(token))


if __name__ == "__main__":
    asyncio.run(main())

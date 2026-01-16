#!/usr/bin/env python3
import os
import sqlite3
from telebot import TeleBot, types

# Get token from environment for safety (do NOT hard-code tokens in source)
TOKEN = os.environ.get("TELEGRAM_TOKEN", "REPLACE_WITH_YOUR_TOKEN")
if TOKEN == "REPLACE_WITH_YOUR_TOKEN":
    raise SystemExit("Set TELEGRAM_TOKEN environment variable before running this script.")

bot = TeleBot(TOKEN)

DB_PATH = "market.db"
user_state = {}

def init_db():
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.cursor()
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT,
            name TEXT
        )
        """)
        conn.commit()
    finally:
        conn.close()

def insert_item(category: str, name: str):
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO items (category, name) VALUES (?, ?)", (category, name))
        conn.commit()
    finally:
        conn.close()

def fetch_items(category: str):
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM items WHERE category=?", (category,))
        return [row[0] for row in cursor.fetchall()]
    finally:
        conn.close()

# Initialize database on startup
init_db()

# --- Handlers ---

@bot.message_handler(commands=['start'])
def start(message):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add("🛒 Գնորդ", "📦 Վաճառող")
    bot.send_message(message.chat.id, "Ո՞վ եք ուզում լինել", reply_markup=kb)

@bot.message_handler(func=lambda m: m.text in ["🛒 Գնորդ", "📦 Վաճառող"])
def role(message):
    user_state[message.chat.id] = {"role": message.text}
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add("📱 Էլեկտրոնիկա", "👕 Հագուստ", "📦 Այլ")
    bot.send_message(message.chat.id, "Ընտրեք կատեգորիա", reply_markup=kb)

@bot.message_handler(func=lambda m: m.text in ["📱 Էլեկտրոնիկա", "👕 Հագուստ", "📦 Այլ"])
def category(message):
    chat_id = message.chat.id
    if chat_id not in user_state or "role" not in user_state[chat_id]:
        bot.send_message(chat_id, "Խնդրում ենք առաջինը ընտրել ձեր դեր /start հրահանգով։")
        return

    role = user_state[chat_id]["role"]
    category = message.text
    user_state[chat_id]["category"] = category

    if role == "📦 Վաճառող":
        bot.send_message(chat_id, "Գրեք ապրանքի անունը")
        bot.register_next_step_handler(message, save_item)
    else:
        items = fetch_items(category)
        if not items:
            bot.send_message(chat_id, "Այս կատեգորիայում ապրանք չկա")
        else:
            text = "Վաճառվող իրեր:\n\n"
            for name in items:
                text += f"• {name}\n"
            bot.send_message(chat_id, text)

def save_item(message):
    chat_id = message.chat.id
    if chat_id not in user_state or "category" not in user_state[chat_id]:
        bot.send_message(chat_id, "Խնդրվում է սկզբից ընտրել կատեգորիան")
        return

    category = user_state[chat_id]["category"]
    name = message.text.strip()
    if not name:
        bot.send_message(chat_id, "Ապրանքի անունը չի կարող լինել դատարկ։ Խնդրում ենք փորձել նույնը:")
        bot.register_next_step_handler(message, save_item)
        return

    insert_item(category, name)
    bot.send_message(chat_id, "✅ Ապրանքը ավելացվեց")

if __name__ == "__main__":
    # start polling (non-stop)
    bot.polling(non_stop=True)
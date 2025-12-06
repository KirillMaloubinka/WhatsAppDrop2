import logging
from datetime import datetime
from telegram import (
    __version__ as ptb_version,
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    WebAppInfo,
    InputFile,
)
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)

BOT_TOKEN = "8599848379:AAF-EgM50fP59W5QEvMKVbsvkWVtOstLoNM"
ADMIN_ID = 8500766185
EXAMPLE_IMAGE_PATH = "/mnt/data/eace9e2d-7a93-47aa-969c-52cef9d4c1b9.png"

# ==========================================
# Состояния
# ==========================================
BOT_OPEN = True
TARIFFS = {"kz6": True, "kz7": True, "kz8": True}


# ==========================================
# Логи номеров
# ==========================================
def log_number(user_id, username, category, number, context):
    logs = context.bot_data.setdefault("logs", [])
    logs.append({
        "user_id": user_id,
        "username": username,
        "category": category,
        "number": number,
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })


# ==========================================
# /start
# ==========================================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not BOT_OPEN:
        await update.message.reply_text(
            "⚠️ Бот закрыт. Сегодня выходной. Работать будет с понедельника."
        )
        return

    context.user_data["waiting_number"] = False
    text = "👋 Добро пожаловать!\n\nВыберите действие:"
    keyboard = [
        [InlineKeyboardButton("📝 Сдать номер", callback_data="submit_number"),
         InlineKeyboardButton("⏳ Очередь", callback_data="queue")],
        [InlineKeyboardButton("🌐 Web App", web_app=WebAppInfo(url="https://example.com/webapp")),
         InlineKeyboardButton("🌐 Открыть сайт", url="https://example.com")],
        [InlineKeyboardButton("🍽️ Обеды, Перерывы", callback_data="meals"),
         InlineKeyboardButton("📦 Архив", callback_data="archive")],
        [InlineKeyboardButton("📞 Техподдержка и Администрация", callback_data="support")]
    ]
    try:
        await update.message.reply_photo(photo=InputFile(EXAMPLE_IMAGE_PATH))
    except:
        pass
    await update.message.reply_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard))


# ==========================================
# Админ-панель
# ==========================================
async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("❌ Доступ запрещён.")
        return
    keyboard = [
        [InlineKeyboardButton(f"{'✅' if TARIFFS['kz6'] else '🔴'} KZ 6", callback_data="toggle_kz6"),
         InlineKeyboardButton(f"{'✅' if TARIFFS['kz7'] else '🔴'} KZ 7", callback_data="toggle_kz7"),
         InlineKeyboardButton(f"{'✅' if TARIFFS['kz8'] else '🔴'} KZ 8", callback_data="toggle_kz8")],
        [InlineKeyboardButton("📜 Просмотреть логи", callback_data="view_logs"),
         InlineKeyboardButton("📊 Статистика", callback_data="view_stats")],
        [InlineKeyboardButton("⬅️ Назад", callback_data="back_to_main")]
    ]
    await update.message.reply_text("🛠 Админ-панель", reply_markup=InlineKeyboardMarkup(keyboard))


# ==========================================
# Админ-панель кнопки
# ==========================================
async def admin_panel_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data.startswith("toggle_"):
        tariff = data.split("_")[1]
        TARIFFS[tariff] = not TARIFFS[tariff]
        await query.edit_message_text(f"✅ Тариф {tariff.upper()} теперь {'включен' if TARIFFS[tariff] else 'выключен'}.",
                                      reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Назад", callback_data="admin")]]))
        return

    if data == "view_logs":
        logs = context.bot_data.get("logs", [])
        text = "📜 Логи пустые." if not logs else "📜 Логи последних 20 номеров:\n\n" + "\n".join(
            f"{item['time']} | @{item['username']} | {item['category']} | {item['number']}" for item in logs[-20:]
        )
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Назад", callback_data="admin")]]))
        return

    if data == "view_stats":
        users = context.bot_data.get("users", {})
        total_users = len(users)
        total_numbers = sum(len(u.get("numbers", [])) for u in users.values())
        text = f"📊 Статистика:\n• Всего пользователей: {total_users}\n• Всего номеров: {total_numbers}"
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Назад", callback_data="admin")]]))
        return


# ==========================================
# Меню сдачи номеров
# ==========================================
async def show_submit_menu(query, context):
    text = "Выберите отдел\n\nОтвяз номеров — без выплаты ⚠️"
    keyboard = [
        [InlineKeyboardButton(f"{'✅' if TARIFFS['kz6'] else '🔴'} KZ 6$/25 Мин ВЫХОДНОЙ", callback_data="kz6")],
        [InlineKeyboardButton(f"{'✅' if TARIFFS['kz7'] else '🔴'} KZ 10$/40 Мин", callback_data="kz7")],
        [InlineKeyboardButton(f"{'✅' if TARIFFS['kz8'] else '🔴'} KZ 8$/25 Мин БХ", callback_data="kz8")],
        [InlineKeyboardButton("⬅️ Назад", callback_data="back_to_main")]
    ]
    await query.edit_message_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard))

# ==========================================
# Форма ввода номера
# ==========================================
async def show_number_form(query, context, category):
    if not TARIFFS.get(category, False):
        await query.edit_message_text(
            "❌ Категория временно недоступна.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Назад", callback_data="back_to_submit_menu")]])
        )
        return

    text = f"📱 Отправьте номера для раздела {category}:\n• По одному на строку\n• Форматы: +77990001234 / 87990001234\n❗ ОТВЯЗ НОМЕРА — БЕЗ ВЫПЛАТЫ ❗"
    keyboard = [[InlineKeyboardButton("⬅️ Назад", callback_data="back_to_submit_menu")]]
    context.user_data["waiting_number"] = True
    context.user_data["current_category"] = category
    await query.edit_message_text(text=text, reply_markup=InlineKeyboardMarkup(keyboard))
    keyboard.append([InlineKeyboardButton("⬅️ Назад", callback_data="back_to_main")])
    # или для подменю:
    keyboard.append([InlineKeyboardButton("⬅️ Назад", callback_data="back_to_submit_menu")])


# ==========================================
# Очередь
# ==========================================
async def show_queue(update: Update, context: ContextTypes.DEFAULT_TYPE):
    queue = context.bot_data.get("queue", [])
    user_id = update.effective_user.id
    if not queue:
        await update.callback_query.edit_message_text("⏳ Очередь пустая.")
        return
    pos = next((i for i, item in enumerate(queue) if item["user_id"] == user_id), None)
    text = f"⏳ Вы в очереди под номером {pos+1} из {len(queue)}." if pos is not None else f"⏳ Сейчас в очереди {len(queue)} человек."
    await update.callback_query.edit_message_text(text)


# ==========================================
# Очередь админу и ответ
# ==========================================
async def send_next_in_queue(context):
    queue = context.bot_data.get("queue", [])
    if not queue:
        await context.bot.send_message(chat_id=ADMIN_ID, text="✅ Очередь пуста.")
        return
    item = queue[0]
    keyboard = [[InlineKeyboardButton("Ответить пользователю", callback_data=f"admin_reply:{item['user_id']}")]]
    await context.bot.send_message(chat_id=ADMIN_ID,
                                   text=f"📩 Новый номер от @{item['username']} ({item['user_id']}):\n{item['number']}\nКатегория: {item['category']}",
                                   reply_markup=InlineKeyboardMarkup(keyboard))


# ==========================================
# Сообщения (номера и фото)
# ==========================================
async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    # Админ фото
    if context.bot_data.get("admin_waiting_for_photo") and user_id == ADMIN_ID and update.message.photo:
        queue = context.bot_data.get("queue", [])
        if not queue:
            await update.message.reply_text("✅ Очередь пуста.")
            context.bot_data["admin_waiting_for_photo"] = False
            return
        item = queue.pop(0)
        await context.bot.send_photo(chat_id=item["user_id"], photo=update.message.photo[-1].file_id,
                                     caption=f"📨 Сообщение от администратора для номера: {item['number']}")
        await update.message.reply_text(f"📨 Фото отправлено пользователю @{item['username']}.")
        context.bot_data["admin_waiting_for_photo"] = False
        await send_next_in_queue(context)
        return

    # Пользователь номер
    if context.user_data.get("waiting_number") and update.message.text:
        number = update.message.text
        category = context.user_data.get("current_category", "?")
        queue = context.bot_data.setdefault("queue", [])
        queue.append({"user_id": user_id, "username": update.effective_user.username,
                      "number": number, "category": category})
        log_number(user_id, update.effective_user.username, category, number, context)
        context.user_data.setdefault("archive", []).append({"number": number, "category": category})
        users = context.bot_data.setdefault("users", {})
        users.setdefault(user_id, {"username": update.effective_user.username, "first_name": update.effective_user.first_name, "numbers": []})
        users[user_id]["numbers"].append(number)
        await update.message.reply_text("✔ Номер добавлен в очередь. Ожидайте ответа администратора.")
        context.user_data["waiting_number"] = False
        if len(queue) == 1:
            await send_next_in_queue(context)
        return


# ==========================================
# Callback кнопки
# ==========================================
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data == "back_to_main":
        await start(update, context)
        return

    if data == "back_to_submit_menu":
        await show_submit_menu(query, context)
        return
    if data == "submit_number":
        await show_submit_menu(query, context)
    elif data == "back_to_main":
        await start(update, context)
    elif data == "back_to_submit_menu":
        await show_submit_menu(query, context)
    elif data in ["kz6", "kz7", "kz8"]:
        await show_number_form(query, context, data)
    elif data == "queue":
        await show_queue(update, context)
    elif data.startswith("admin_reply:"):
        context.bot_data["reply_to"] = int(data.split(":")[1])
        context.bot_data["admin_waiting_for_photo"] = True
        await query.edit_message_text(f"✉️ Отправьте фото — я передам его пользователю ({context.bot_data['reply_to']}).")
    elif data == "meals":
        await query.edit_message_text("🍽️ Обеды и Перерывы\n\n(Расписание перерывов здесь)")
    elif data == "archive":
        archive = context.user_data.get("archive", [])
        text = "📦 Архив пуст." if not archive else "📦 Ваши номера:\n" + "\n".join(f"• {i['number']} ({i['category']})" for i in archive)
        await query.edit_message_text(text)
    elif data == "support":
        await query.edit_message_text("📞 Техподдержка: @whatsapp_drop_support")
    elif data == "admin":
        await admin_panel(update, context)

# Закрыть бот (для админа)
async def close_bot(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global BOT_OPEN
    if update.effective_user.id != ADMIN_ID:
        return
    BOT_OPEN = False
    await update.message.reply_text("❌ Бот закрыт. Пользователи не смогут пользоваться ботом.")

# Открыть бот (для админа)
async def open_bot(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global BOT_OPEN
    if update.effective_user.id != ADMIN_ID:
        return
    BOT_OPEN = True
    await update.message.reply_text("✅ Бот открыт. Пользователи снова могут им пользоваться.")


# ==========================================
# Команды админа /s и /vx
# ==========================================
async def admin_send(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if len(context.args) < 2:
        await update.message.reply_text("❌ Формат:\n/s <номер> <текст>")
        return
    number = context.args[0]
    message_text = " ".join(context.args[1:])
    target_user_id = None

    # ищем в очереди
    for item in context.bot_data.get("queue", []):
        if item["number"] == number:
            target_user_id = item["user_id"]
            break
    # ищем в users
    if not target_user_id:
        for uid, info in context.bot_data.get("users", {}).items():
            if number in info.get("numbers", []):
                target_user_id = uid
                break
    if not target_user_id:
        await update.message.reply_text("❌ Этот номер не найден.")
        return
    await context.bot.send_message(chat_id=target_user_id, text=f"📨 Сообщение от администратора:\n{message_text}")
    await update.message.reply_text(f"✅ Сообщение отправлено пользователю ID {target_user_id}")


async def vx_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global BOT_OPEN
    if update.effective_user.id != ADMIN_ID:
        return
    BOT_OPEN = False
    await update.message.reply_text("❌ Бот закрыт на выходной. Пользователи не смогут отправлять номера.")


# ==========================================
# /myid
# ==========================================
async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"Ваш ID: {update.effective_user.id}")


# ==========================================
# Запуск бота
# ==========================================
def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    # команды
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin_panel))
    app.add_handler(CommandHandler("myid", myid))
    app.add_handler(CommandHandler("s", admin_send))
    app.add_handler(CommandHandler("vx", vx_command))
    app.add_handler(CommandHandler("l", close_bot))
    app.add_handler(CommandHandler("u", open_bot))
    # кнопки
    app.add_handler(CallbackQueryHandler(admin_panel_buttons, pattern="^toggle_|view_logs|view_stats$"))
    app.add_handler(CallbackQueryHandler(button_handler))
    # сообщения
    app.add_handler(MessageHandler(filters.ALL, message_handler))

    logging.info("Bot started. PTB version: %s", ptb_version)
    app.run_polling()


if __name__ == "__main__":
    main()

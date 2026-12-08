import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters
from config import BOT_TOKEN, MEDIA_KEYS
from database import init_db, connect
from permissions import is_owner, is_sudo, grant_sudo, revoke_sudo
from match import create_match, get_match, submit_choice

logging.basicConfig(level=logging.INFO)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    with connect() as con:
        con.execute("INSERT OR REPLACE INTO registered_users VALUES(?,?,?)",
                    (u.id, u.username, u.first_name))
    await update.message.reply_text("🏏 Makda Cricket Bot registered. Keep this DM open for bowling turns.")

async def startcricket(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user, chat = update.effective_user, update.effective_chat
    if chat.type == "private":
        await update.message.reply_text("Start matches inside a group.")
        return
    if not is_sudo(user.id):
        await update.message.reply_text("Owner or sudo permission required.")
        return
    if not context.args or context.args[0].lower() not in ("solo", "team"):
        await update.message.reply_text("Usage: /startcricket solo 3 | /startcricket solo 6 | /startcricket team")
        return
    mode = context.args[0].lower()
    spell = 6
    if mode == "solo":
        if len(context.args) < 2 or context.args[1] not in ("3", "6"):
            await update.message.reply_text("Choose a Solo spell: /startcricket solo 3 OR /startcricket solo 6")
            return
        spell = int(context.args[1])
    create_match(chat.id, mode, user.id, spell)
    await update.message.reply_text(f"🏏 {mode.upper()} match created. Spell: {spell} balls.")

async def join(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    if chat.type == "private":
        await update.message.reply_text("Solo queue is available in the match group only.")
        return
    m = get_match(chat.id)
    if not m or m["mode"] != "solo":
        await update.message.reply_text("No Solo match is accepting queue entries.")
        return
    with connect() as con:
        con.execute("INSERT OR IGNORE INTO solo_queue(chat_id,user_id) VALUES(?,?)",
                    (chat.id, update.effective_user.id))
        count = con.execute("SELECT COUNT(*) FROM solo_queue WHERE chat_id=?", (chat.id,)).fetchone()[0]
    await update.message.reply_text(f"Added to Solo queue. Waiting for an opponent. Queue: {count}")

async def score(update: Update, context: ContextTypes.DEFAULT_TYPE):
    m = get_match(update.effective_chat.id)
    if not m:
        await update.message.reply_text("No match in this group.")
        return
    await update.message.reply_text(
        f"🏏 Makda Cricket Bot | {m['mode'].upper()}\nScore: {m['score']}/{m['wickets']}\n"
        f"Balls: {m['balls']} | Spell: {m['spell_balls']}")

async def teams(update: Update, context: ContextTypes.DEFAULT_TYPE):
    m = get_match(update.effective_chat.id)
    if not m:
        await update.message.reply_text("No match in this group.")
        return
    await update.message.reply_text(
        f"Batter: {m['batter_id'] or 'Not assigned'}\nBowler: {m['bowler_id'] or 'Not assigned'}")

async def batting(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == "private":
        await update.message.reply_text("Batting is only allowed in the match group.")
        return
    m = get_match(update.effective_chat.id)
    if not m or not m["batter_id"]:
        await update.message.reply_text("No batter is assigned yet.")
        return
    if update.effective_user.id != m["batter_id"]:
        await update.message.reply_text("Only the assigned batter can submit.")
        return
    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text("Usage: /batting NUMBER")
        return
    value = int(context.args[0])
    low = 1 if m["mode"] == "solo" else 0
    if not low <= value <= 6:
        await update.message.reply_text(f"Your number must be {low}–6.")
        return
    await update.message.reply_text(submit_choice(update.effective_chat.id, update.effective_user.id, value))

async def sudo_grant(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_owner(update.effective_user.id):
        await update.message.reply_text("Owner only.")
        return
    msg = update.message.reply_to_message
    if msg:
        target = msg.from_user.id
    elif context.args and context.args[0].isdigit():
        target = int(context.args[0])
    else:
        await update.message.reply_text("Reply to a user's message or use /makda USER_ID.")
        return
    grant_sudo(target)
    await update.message.reply_text(f"Granted sudo access to {target}.")

async def rmsudo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_owner(update.effective_user.id):
        await update.message.reply_text("Owner only.")
        return
    msg = update.message.reply_to_message
    if msg:
        target = msg.from_user.id
    elif context.args and context.args[0].isdigit():
        target = int(context.args[0])
    else:
        await update.message.reply_text("Reply to a user's message or use /rmsudo USER_ID.")
        return
    revoke_sudo(target)
    await update.message.reply_text(f"Revoked sudo access from {target}.")

async def setmedia(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_sudo(update.effective_user.id):
        await update.message.reply_text("Host permission required.")
        return
    if not context.args or context.args[0] not in MEDIA_KEYS:
        await update.message.reply_text("Usage: reply to photo/video with /setmedia KEY")
        return
    msg = update.message.reply_to_message
    if not msg:
        await update.message.reply_text("Reply to a photo or video with /setmedia KEY.")
        return
    fid = msg.photo[-1].file_id if msg.photo else (msg.video.file_id if msg.video else None)
    if not fid:
        await update.message.reply_text("Supported media: photo or video.")
        return
    with connect() as con:
        con.execute("INSERT OR IGNORE INTO media VALUES(?,?)", (context.args[0], fid))
    await update.message.reply_text(f"Saved {context.args[0]} media.")

async def showmedia(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /showmedia KEY")
        return
    with connect() as con:
        row = con.execute("SELECT file_id FROM media WHERE media_key=? LIMIT 1",
                          (context.args[0],)).fetchone()
    if not row:
        await update.message.reply_text("No media saved for that key.")
    else:
        await update.message.reply_photo(row["file_id"])

async def media_keys(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("42 keys:\n" + ", ".join(MEDIA_KEYS))

async def private_bowling(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type != "private" or not update.message.text:
        return
    text = update.message.text.strip()
    if not text.isdigit():
        return
    value = int(text)
    if not 1 <= value <= 6:
        await update.message.reply_text("Bowling number must be 1–6.")
        return
    uid = update.effective_user.id
    with connect() as con:
        rows = con.execute("""SELECT chat_id FROM matches WHERE bowler_id=?
            AND status IN ('ready','waiting_choices')""", (uid,)).fetchall()
    if not rows:
        await update.message.reply_text("You are not assigned as the active bowler.")
        return
    chat_id = rows[0]["chat_id"]
    result = submit_choice(chat_id, uid, value)
    await update.message.reply_text("Your bowling choice is locked secretly.")
    if not result.startswith("Choice locked"):
        await context.bot.send_message(chat_id, result)


def main():
    if not BOT_TOKEN:
        raise RuntimeError("Set BOT_TOKEN in your hosting environment.")

    init_db()

    app = Application.builder().token(BOT_TOKEN).build()

    for command, callback in [
        ("start", start),
        ("startcricket", startcricket),
        ("join", join),
        ("score", score),
        ("teams", teams),
        ("batting", batting),
        ("makda", sudo_grant),
        ("makdi", sudo_grant),
        ("rmsudo", rmsudo),
        ("setmedia", setmedia),
        ("showmedia", showmedia),
        ("media_keys", media_keys)
    ]:
        app.add_handler(CommandHandler(command, callback))

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            private_bowling
        )
    )

    logging.info("Makda Cricket Bot starting")
    app.run_polling()


if __name__ == "__main__":
    import asyncio
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    main()


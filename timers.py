import asyncio
from config import TURN_SECONDS, REMINDER_SECONDS

async def turn_timer(context, chat_id, user_id, label="your turn"):
    for remaining in sorted(REMINDER_SECONDS, reverse=True):
        await asyncio.sleep(max(0, TURN_SECONDS-remaining))
        await context.bot.send_message(chat_id, f"⏳ {remaining}s left for {user_id}: {label}.")
    await asyncio.sleep(max(0, TURN_SECONDS-max(REMINDER_SECONDS)))
    return "timeout"

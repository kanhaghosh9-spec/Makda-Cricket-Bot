from database import connect

def save_media(key,file_id,caption=None):
    with connect() as con:
        con.execute("INSERT OR REPLACE INTO media(media_key,file_id,caption) VALUES(?,?,?)",(key,file_id,caption))

def get_media(key):
    with connect() as con:
        row=con.execute("SELECT file_id,caption FROM media WHERE media_key=? ORDER BY rowid DESC LIMIT 1",(key,)).fetchone()
        return dict(row) if row else None

async def send_media(bot,chat_id,key,caption=None):
    item=get_media(key)
    if not item:
        return False
    cap=caption or item["caption"]
    await bot.send_animation(chat_id,item["file_id"],caption=cap) if item["file_id"] else None
    return True

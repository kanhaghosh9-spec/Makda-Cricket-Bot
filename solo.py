from database import connect
from match import get_match, create_match, set_players, add_player, set_match_status

def join_solo(chat_id, user_id):
    with connect() as con:
        m = con.execute("SELECT * FROM matches WHERE chat_id=?", (chat_id,)).fetchone()
        if not m or m["mode"] != "solo" or m["status"] not in ("registration","waiting"):
            return {"ok":False,"message":"No Solo registration is open in this group."}
        con.execute("INSERT OR IGNORE INTO solo_queue(chat_id,user_id) VALUES(?,?)",(chat_id,user_id))
        rows = con.execute("SELECT user_id FROM solo_queue WHERE chat_id=? ORDER BY joined_at",(chat_id,)).fetchall()
        return {"ok":True,"count":len(rows),"players":[r["user_id"] for r in rows]}

def leave_solo(chat_id, user_id):
    with connect() as con:
        cur = con.execute("DELETE FROM solo_queue WHERE chat_id=? AND user_id=?",(chat_id,user_id))
        return cur.rowcount > 0

def solo_teams(chat_id):
    with connect() as con:
        return [r["user_id"] for r in con.execute("SELECT user_id FROM solo_queue WHERE chat_id=? ORDER BY joined_at",(chat_id,))]

def start_solo(chat_id, host_id, player_ids, bot_opponent=False):
    if not player_ids:
        return False
    batter = player_ids[0]
    bowler = player_ids[1] if len(player_ids)>1 else -1
    with connect() as con:
        con.execute("DELETE FROM solo_queue WHERE chat_id=?",(chat_id,))
    add_player(chat_id,batter,"A")
    if not bot_opponent:
        add_player(chat_id,bowler,"B")
    set_players(chat_id,batter,bowler)
    return True

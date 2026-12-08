from database import connect

def get_match(chat_id):
    with connect() as con:
        row = con.execute("SELECT * FROM matches WHERE chat_id=?", (chat_id,)).fetchone()
        return dict(row) if row else None

def create_match(chat_id, mode, host_id, spell_balls=6):
    with connect() as con:
        con.execute("""INSERT OR REPLACE INTO matches
        (chat_id,mode,status,host_id,spell_balls)
        VALUES(?,?, 'waiting', ?, ?)""", (chat_id, mode, host_id, spell_balls))

def set_players(chat_id, batter_id, bowler_id):
    with connect() as con:
        con.execute("UPDATE matches SET batter_id=?,bowler_id=?,status='ready' WHERE chat_id=?",
                    (batter_id, bowler_id, chat_id))

def submit_choice(chat_id, user_id, choice):
    with connect() as con:
        m = con.execute("SELECT * FROM matches WHERE chat_id=?", (chat_id,)).fetchone()
        if not m or m["status"] not in ("ready", "waiting_choices"):
            return "No active ball is waiting."
        if user_id == m["batter_id"]:
            if m["batter_choice"] is not None:
                return "Your batting choice is already locked."
            con.execute("UPDATE matches SET batter_choice=?,status='waiting_choices' WHERE chat_id=?",
                        (choice, chat_id))
        elif user_id == m["bowler_id"]:
            if m["bowler_choice"] is not None:
                return "Your bowling choice is already locked."
            con.execute("UPDATE matches SET bowler_choice=?,status='waiting_choices' WHERE chat_id=?",
                        (choice, chat_id))
        else:
            return "You are not assigned to this ball."
        m = con.execute("SELECT * FROM matches WHERE chat_id=?", (chat_id,)).fetchone()
        if m["batter_choice"] is None or m["bowler_choice"] is None:
            return "Choice locked secretly. Waiting for the other player."
        batter, bowler = m["batter_choice"], m["bowler_choice"]
        if batter == bowler:
            con.execute("""UPDATE matches SET wickets=wickets+1,balls=balls+1,
                consecutive_zeros=0,batter_choice=NULL,bowler_choice=NULL,status='ready'
                WHERE chat_id=?""", (chat_id,))
            return f"WICKET! Both chose {batter}."
        zeros = m["consecutive_zeros"] + 1 if batter == 0 else 0
        score, wickets = m["score"] + batter, m["wickets"]
        result = f"{batter} run(s). Score: {score}/{wickets}."
        if zeros >= 4:
            wickets += 1
            zeros = 0
            result += " Four consecutive zeros: batter OUT."
        con.execute("""UPDATE matches SET score=?,wickets=?,balls=balls+1,
            consecutive_zeros=?,batter_choice=NULL,bowler_choice=NULL,status='ready'
            WHERE chat_id=?""", (score, wickets, zeros, chat_id))
        return result

"""Persistent cricket match engine. Choices are private until both players submit."""
from database import connect
import random

def get_match(chat_id):
    with connect() as con:
        row = con.execute("SELECT * FROM matches WHERE chat_id=?", (chat_id,)).fetchone()
        return dict(row) if row else None

def create_match(chat_id, mode, host_id, overs=5, balls_per_over=6):
    with connect() as con:
        con.execute("""INSERT OR REPLACE INTO matches
          (chat_id,mode,status,host_id,overs,balls_per_over,innings,batting_team,score,wickets,balls,
           batter_id,bowler_id,batter_choice,bowler_choice,consecutive_zeros)
          VALUES(?,?, 'registration', ?, ?, ?,1,'A',0,0,0,NULL,NULL,NULL,NULL,0)""",
          (chat_id, mode, host_id, overs, balls_per_over))
        con.execute("DELETE FROM match_players WHERE chat_id=?", (chat_id,))
        con.execute("DELETE FROM ball_log WHERE chat_id=?", (chat_id,))

def set_players(chat_id, batter_id, bowler_id, status="ready"):
    with connect() as con:
        con.execute("""UPDATE matches SET batter_id=?,bowler_id=?,status=?,batter_choice=NULL,
                    bowler_choice=NULL,updated_at=CURRENT_TIMESTAMP WHERE chat_id=?""",
                    (batter_id, bowler_id, status, chat_id))

def add_player(chat_id, user_id, team, role="player"):
    with connect() as con:
        con.execute("INSERT OR REPLACE INTO match_players(chat_id,user_id,team,role) VALUES(?,?,?,?)",
                    (chat_id, user_id, team, role))

def submit_choice(chat_id, user_id, choice):
    if not 0 <= int(choice) <= 6:
        return {"ok": False, "message": "Choice must be between 0 and 6."}
    with connect() as con:
        m = con.execute("SELECT * FROM matches WHERE chat_id=?", (chat_id,)).fetchone()
        if not m or m["status"] not in ("ready", "waiting_choices"):
            return {"ok": False, "message": "No active ball is waiting."}
        if user_id == m["batter_id"]:
            if m["batter_choice"] is not None:
                return {"ok": False, "message": "Your batting choice is already locked."}
            con.execute("UPDATE matches SET batter_choice=?,status='waiting_choices' WHERE chat_id=?",
                        (choice, chat_id))
            if m["bowler_id"] == -1:
                # Solo practice opponent: a randomized automated bowler.
                con.execute("UPDATE matches SET bowler_choice=? WHERE chat_id=?",
                            (random.randint(0, 6), chat_id))
        elif user_id == m["bowler_id"] and m["bowler_id"] != -1:
            if m["bowler_choice"] is not None:
                return {"ok": False, "message": "Your bowling choice is already locked."}
            con.execute("UPDATE matches SET bowler_choice=?,status='waiting_choices' WHERE chat_id=?",
                        (choice, chat_id))
        else:
            return {"ok": False, "message": "You are not assigned to this ball."}
        m = con.execute("SELECT * FROM matches WHERE chat_id=?", (chat_id,)).fetchone()
        if m["batter_choice"] is None or m["bowler_choice"] is None:
            return {"ok": True, "resolved": False, "message": "Choice locked secretly. Waiting for the other player."}

        bat, bowl = m["batter_choice"], m["bowler_choice"]
        wicket = int(bat == bowl)
        runs = 0 if wicket else bat
        score = m["score"] + runs
        wickets = m["wickets"] + wicket
        balls = m["balls"] + 1
        zeros = 0 if bat else m["consecutive_zeros"] + 1
        over_no, ball_no = divmod(m["balls"], m["balls_per_over"])
        if zeros >= 4:
            wicket = 1
            wickets += 1
            zeros = 0
        result = "WICKET! Batter dismissed." if wicket else f"{runs} run(s)."
        con.execute("""INSERT INTO ball_log(chat_id,innings,over_no,ball_no,batter_id,bowler_id,
                     bat_choice,bowl_choice,runs,wicket,result) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                    (chat_id,m["innings"],over_no+1,ball_no+1,m["batter_id"],m["bowler_id"],
                     bat,bowl,runs,wicket,result))
        con.execute("""UPDATE matches SET score=?,wickets=?,balls=?,consecutive_zeros=?,
                     batter_choice=NULL,bowler_choice=NULL,status='ready',updated_at=CURRENT_TIMESTAMP
                     WHERE chat_id=?""", (score,wickets,balls,zeros,chat_id))
        # Player-level stats are updated only for actual batting runs and dismissals.
        if runs:
            con.execute("""INSERT INTO player_stats(user_id,runs) VALUES(?,?)
                         ON CONFLICT(user_id) DO UPDATE SET runs=runs+excluded.runs""",
                        (m["batter_id"],runs))
            con.execute("UPDATE match_players SET runs=runs+?,balls=balls+1 WHERE chat_id=? AND user_id=?",
                        (runs,chat_id,m["batter_id"]))
        else:
            con.execute("UPDATE match_players SET balls=balls+1 WHERE chat_id=? AND user_id=?",
                        (chat_id,m["batter_id"]))
        if wicket:
            con.execute("""INSERT INTO player_stats(user_id,wickets) VALUES(?,1)
                         ON CONFLICT(user_id) DO UPDATE SET wickets=wickets+1""", (m["bowler_id"],))
            con.execute("UPDATE match_players SET wickets=wickets+1 WHERE chat_id=? AND user_id=?",
                        (chat_id,m["bowler_id"]))
        updated = con.execute("SELECT * FROM matches WHERE chat_id=?", (chat_id,)).fetchone()
        innings_done = updated["balls"] >= updated["overs"]*updated["balls_per_over"] or updated["wickets"] >= 10
        if updated["target"] is not None and updated["score"] >= updated["target"]:
            innings_done = True
        return {"ok": True, "resolved": True, "message": result, "runs": runs, "wicket": bool(wicket),
                "score": score, "wickets": wickets, "balls": balls, "innings_done": innings_done,
                "match": dict(updated)}

def start_innings(chat_id, batter_id, bowler_id, innings=1, target=None, batting_team="A"):
    with connect() as con:
        con.execute("""UPDATE matches SET innings=?,target=?,batting_team=?,score=0,wickets=0,balls=0,
          batter_id=?,bowler_id=?,batter_choice=NULL,bowler_choice=NULL,consecutive_zeros=0,
          status='ready',updated_at=CURRENT_TIMESTAMP WHERE chat_id=?""",
          (innings,target,batting_team,batter_id,bowler_id,chat_id))

def set_match_status(chat_id, status):
    with connect() as con:
        con.execute("UPDATE matches SET status=?,updated_at=CURRENT_TIMESTAMP WHERE chat_id=?", (status,chat_id))

def get_ball_log(chat_id, limit=12):
    with connect() as con:
        return [dict(r) for r in con.execute(
            "SELECT * FROM ball_log WHERE chat_id=? ORDER BY id DESC LIMIT ?", (chat_id,limit))]

from database import connect
from match import get_match, add_player, start_innings, set_match_status

def claim_host(chat_id, user_id, overs=5):
    m=get_match(chat_id)
    if m and m["status"] not in ("registration","waiting"):
        return False,"A match is already running."
    if not m:
        from match import create_match
        create_match(chat_id,"team",user_id,overs,6)
    else:
        with connect() as con:
            con.execute("UPDATE matches SET mode='team',host_id=?,overs=?,balls_per_over=6,status='registration' WHERE chat_id=?",(user_id,overs,chat_id))
    return True,"Host status claimed. Teams can now register."

def join_team(chat_id,user_id,team_name):
    team_name=team_name.upper()
    if team_name not in ("A","B"): return False,"Choose Team A or Team B."
    m=get_match(chat_id)
    if not m or m["mode"]!="team" or m["status"]!="registration":
        return False,"Team registration is not open."
    with connect() as con:
        other=con.execute("SELECT team FROM match_players WHERE chat_id=? AND user_id=?",(chat_id,user_id)).fetchone()
        if other and other["team"]!=team_name:
            return False,"You are already registered for the other team."
        con.execute("INSERT OR REPLACE INTO match_players(chat_id,user_id,team,role) VALUES(?,?,?,'player')",
                    (chat_id,user_id,team_name))
        count=con.execute("SELECT COUNT(*) FROM match_players WHERE chat_id=? AND team=?",(chat_id,team_name)).fetchone()[0]
    return True,f"Joined Team {team_name}. Squad size: {count}"

def team_list(chat_id):
    with connect() as con:
        return {t:[r["user_id"] for r in con.execute("SELECT user_id FROM match_players WHERE chat_id=? AND team=? ORDER BY user_id",(chat_id,t))]
                for t in ("A","B")}

def begin_team_match(chat_id,host_id):
    m=get_match(chat_id)
    if not m or m["host_id"]!=host_id: return False,"Only the host can start the match."
    squads=team_list(chat_id)
    if not squads["A"] or not squads["B"]: return False,"Both teams need at least one player."
    set_match_status(chat_id,"toss")
    return True,"Both teams are ready. Toss time: use /toss heads or /toss tails."

def choose_toss(chat_id,host_id,call):
    m=get_match(chat_id)
    if not m or m["host_id"]!=host_id or m["status"]!="toss":
        return False,"Only the host can make the toss call now."
    import random
    result=random.choice(["heads","tails"])
    winner=m["batting_team"] if call.lower()==result else ("B" if m["batting_team"]=="A" else "A")
    with connect() as con:
        con.execute("UPDATE matches SET status='toss_won',batting_team=? WHERE chat_id=?",(winner,chat_id))
    return True,f"Toss: {result.title()} · Team {winner} won. Host: use /batfirst or /bowlfirst."

def select_batting(chat_id,host_id,bat_first=True):
    m=get_match(chat_id)
    if not m or m["host_id"]!=host_id or m["status"]!="toss_won":
        return False,"Toss must be completed first."
    batting=m["batting_team"] if bat_first else ("B" if m["batting_team"]=="A" else "A")
    squads=team_list(chat_id)
    batter=squads[batting][0]
    bowler=squads["B" if batting=="A" else "A"][0]
    start_innings(chat_id,batter,bowler,1,None,batting)
    return True,f"Team {batting} bats first. Captain selection can be refined by /captain."

def captain(chat_id,host_id,team,user_id):
    m=get_match(chat_id)
    if not m or m["host_id"]!=host_id: return False,"Only the host can select captains."
    with connect() as con:
        row=con.execute("SELECT 1 FROM match_players WHERE chat_id=? AND team=? AND user_id=?",(chat_id,team.upper(),user_id)).fetchone()
        if not row: return False,"That player is not in the selected team."
        con.execute("UPDATE match_players SET role='captain' WHERE chat_id=? AND team=?",(chat_id,team.upper()))
        con.execute("UPDATE match_players SET role='player' WHERE chat_id=? AND team=? AND user_id<>?",(chat_id,team.upper(),user_id))
        con.execute("UPDATE matches SET batter_id=CASE WHEN batting_team=? THEN ? ELSE batter_id END WHERE chat_id=?",(team.upper(),user_id,chat_id))
    return True,f"Captain selected: {user_id}"

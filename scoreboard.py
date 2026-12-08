from match import get_match, get_ball_log
from database import connect

def _overs(balls, per_over):
    return f"{balls // per_over}.{balls % per_over}"

def render_scoreboard(chat_id):
    m = get_match(chat_id)
    if not m:
        return "No match in this group."
    rr = (m["score"] * 6 / m["balls"]) if m["balls"] else 0
    left = max(0, m["overs"] * m["balls_per_over"] - m["balls"])
    target_line = f"\n🎯 Target: {m['target']} · Need {max(0,m['target']-m['score'])}" if m["target"] else ""
    lines = [
        "🏏 ELITE CRICKET BOT · LIVE",
        f"📊 {m['score']}/{m['wickets']} · {_overs(m['balls'],m['balls_per_over'])}/{m['overs']} Ov",
        f"CRR: {rr:.2f} · Balls left: {left}{target_line}",
        f"🏏 Innings {m['innings']} · Team {m['batting_team']}",
        f"🟢 Batter: {m['batter_id'] or '—'}",
        f"🥎 Bowler: {m['bowler_id'] or '—'}",
    ]
    with connect() as con:
        players = con.execute("SELECT user_id,runs,balls,wickets,team FROM match_players WHERE chat_id=? ORDER BY team,user_id",
                              (chat_id,)).fetchall()
    if players:
        lines.append("\n👥 SQUAD")
        for p in players:
            lines.append(f"{p['team']} · {p['user_id']}: {p['runs']} ({p['balls']}) · W {p['wickets']}")
    recent = get_ball_log(chat_id, 6)
    if recent:
        lines.append("\nLast balls: " + " | ".join(("W" if b["wicket"] else str(b["runs"])) for b in reversed(recent)))
    return "\n".join(lines)

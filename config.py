import os

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
OWNER_ID = int(os.getenv("OWNER_ID", "0") or 0)
DATABASE_PATH = os.getenv("DATABASE_PATH", "cric_blaze.db")
MINI_APP_URL = os.getenv("MINI_APP_URL", "").strip()
TURN_SECONDS = int(os.getenv("TURN_SECONDS", "50"))
REMINDER_SECONDS = (30, 15, 5)

MEDIA_KEYS = """
welcome solo_banner team_banner toss_video toss_heads toss_tails
striker non_striker batter_entry batting_squad wicket out duck pavilion
dismissed_batter hattrick bowling_call bowler_entry bowling_squad runup
face_ball run_0 run_1 run_2 run_3 run_4 run_5 run_6 four six fifty century
one_fifty double_century scorecard innings_break match_won match_lost
mode_select_poster live_score
""".split()

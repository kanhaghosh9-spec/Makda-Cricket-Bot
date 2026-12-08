import os
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
OWNER_ID = int(os.getenv("OWNER_ID", "0") or 0)
DATABASE_PATH = os.getenv("DATABASE_PATH", "cric_blaze.db")
MEDIA_KEYS = """striker non_striker both_batter striker_locked non_striker_locker
new_batter batter_entry batting_squad wicket out duck pavilion dugout
dismissed_batter hattrick bowling_call bowler_entry bowling_squad runup
face_ball run_0 run_1 run_2 run_3 run_4 run_5 run_6 fifty century
one_fifty double_century scorecard mode_select_poster 0 1 2 3 4 5 6
face toss""".split()

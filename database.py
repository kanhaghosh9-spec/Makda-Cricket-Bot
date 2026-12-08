import sqlite3
from config import DATABASE_PATH

def connect():
    con = sqlite3.connect(DATABASE_PATH, timeout=30)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    con.execute("PRAGMA journal_mode=WAL")
    return con

def init_db():
    with connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS sudo_users(user_id INTEGER PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS registered_users(
            user_id INTEGER PRIMARY KEY, username TEXT, first_name TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS matches(
            chat_id INTEGER PRIMARY KEY, mode TEXT NOT NULL, status TEXT NOT NULL,
            host_id INTEGER NOT NULL, overs INTEGER DEFAULT 5, balls_per_over INTEGER DEFAULT 6,
            innings INTEGER DEFAULT 1, batting_team TEXT DEFAULT 'A',
            score INTEGER DEFAULT 0, wickets INTEGER DEFAULT 0, balls INTEGER DEFAULT 0,
            target INTEGER, batter_id INTEGER, bowler_id INTEGER,
            batter_choice INTEGER, bowler_choice INTEGER, consecutive_zeros INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP, updated_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS solo_queue(
            chat_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
            joined_at TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(chat_id,user_id));
        CREATE TABLE IF NOT EXISTS match_players(
            chat_id INTEGER NOT NULL, user_id INTEGER NOT NULL, team TEXT NOT NULL,
            role TEXT DEFAULT 'player', runs INTEGER DEFAULT 0, balls INTEGER DEFAULT 0,
            wickets INTEGER DEFAULT 0, PRIMARY KEY(chat_id,user_id));
        CREATE TABLE IF NOT EXISTS ball_log(
            id INTEGER PRIMARY KEY AUTOINCREMENT, chat_id INTEGER NOT NULL,
            innings INTEGER NOT NULL, over_no INTEGER NOT NULL, ball_no INTEGER NOT NULL,
            batter_id INTEGER, bowler_id INTEGER, bat_choice INTEGER, bowl_choice INTEGER,
            runs INTEGER DEFAULT 0, wicket INTEGER DEFAULT 0, result TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS media(
            media_key TEXT NOT NULL, file_id TEXT NOT NULL, caption TEXT,
            PRIMARY KEY(media_key,file_id));
        CREATE TABLE IF NOT EXISTS player_stats(
            user_id INTEGER PRIMARY KEY, runs INTEGER DEFAULT 0,
            wickets INTEGER DEFAULT 0, matches INTEGER DEFAULT 0, wins INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS auctions(
            chat_id INTEGER PRIMARY KEY, host_id INTEGER NOT NULL,
            status TEXT DEFAULT 'open', current_bid INTEGER DEFAULT 0,
            current_player TEXT, current_bidder INTEGER);
        CREATE TABLE IF NOT EXISTS auction_players(
            chat_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
            purse INTEGER DEFAULT 1000, spent INTEGER DEFAULT 0,
            PRIMARY KEY(chat_id,user_id));
        CREATE TABLE IF NOT EXISTS tournaments(
            id INTEGER PRIMARY KEY AUTOINCREMENT, chat_id INTEGER NOT NULL,
            host_id INTEGER NOT NULL, name TEXT NOT NULL, status TEXT DEFAULT 'registration',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS tournament_teams(
            tournament_id INTEGER NOT NULL, team_name TEXT NOT NULL,
            captain_id INTEGER, PRIMARY KEY(tournament_id,team_name));
        CREATE INDEX IF NOT EXISTS idx_ball_chat ON ball_log(chat_id, innings);
        """)
        # Safe migrations for databases created by the starter version.
        cols = {r["name"] for r in con.execute("PRAGMA table_info(matches)")}
        migrations = {
            "overs": "INTEGER DEFAULT 5", "balls_per_over": "INTEGER DEFAULT 6",
            "innings": "INTEGER DEFAULT 1", "batting_team": "TEXT DEFAULT 'A'",
            "target": "INTEGER", "updated_at": "TEXT DEFAULT CURRENT_TIMESTAMP",
        }
        for name, decl in migrations.items():
            if name not in cols:
                con.execute(f"ALTER TABLE matches ADD COLUMN {name} {decl}")
        mcols = {r["name"] for r in con.execute("PRAGMA table_info(media)")}
        if "caption" not in mcols:
            con.execute("ALTER TABLE media ADD COLUMN caption TEXT")
        pcols = {r["name"] for r in con.execute("PRAGMA table_info(player_stats)")}
        if "wins" not in pcols:
            con.execute("ALTER TABLE player_stats ADD COLUMN wins INTEGER DEFAULT 0")

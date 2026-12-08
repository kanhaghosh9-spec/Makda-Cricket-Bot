import sqlite3
from config import DATABASE_PATH

def connect():
    con = sqlite3.connect(DATABASE_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS sudo_users(user_id INTEGER PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS registered_users(
            user_id INTEGER PRIMARY KEY, username TEXT, first_name TEXT);
        CREATE TABLE IF NOT EXISTS matches(
            chat_id INTEGER PRIMARY KEY, mode TEXT NOT NULL, status TEXT NOT NULL,
            host_id INTEGER NOT NULL, batter_id INTEGER, bowler_id INTEGER,
            batter_choice INTEGER, bowler_choice INTEGER, score INTEGER DEFAULT 0,
            wickets INTEGER DEFAULT 0, balls INTEGER DEFAULT 0,
            consecutive_zeros INTEGER DEFAULT 0, spell_balls INTEGER DEFAULT 6);
        CREATE TABLE IF NOT EXISTS solo_queue(
            chat_id INTEGER, user_id INTEGER, joined_at TEXT DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY(chat_id,user_id));
        CREATE TABLE IF NOT EXISTS media(
            media_key TEXT NOT NULL, file_id TEXT NOT NULL,
            PRIMARY KEY(media_key,file_id));
        CREATE TABLE IF NOT EXISTS player_stats(
            user_id INTEGER PRIMARY KEY, runs INTEGER DEFAULT 0,
            wickets INTEGER DEFAULT 0, matches INTEGER DEFAULT 0);
        """)

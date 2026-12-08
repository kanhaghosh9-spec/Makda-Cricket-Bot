# Makda Cricket Bot — Starter project

## Run locally
1. Install Python 3.10+.
2. Install dependencies: `pip install -r requirements.txt`
3. Set environment variables from `.env.example` (do not commit your real token).
4. Run `python bot.py`.

## Environment variables
- `BOT_TOKEN`: token from BotFather
- `OWNER_ID`: your numeric Telegram user ID
- `DATABASE_PATH`: optional SQLite database path

## Current starter commands
- `/start`
- `/startcricket solo 3`
- `/startcricket solo 6`
- `/startcricket team`
- `/join`
- `/score`
- `/teams`
- `/batting NUMBER` (group only)
- `/makda` or `/makdi` (owner only; reply to a message or pass user ID)
- `/rmsudo` (owner only; reply to a message or pass user ID)
- `/setmedia KEY` (reply to photo/video; owner or sudo)
- `/showmedia KEY`
- `/media_keys`

## Important status
This is a first foundation build, not the completed bot. It establishes the PTB app, SQLite tables, owner/sudo permissions, match creation, basic queue entry, secret choice storage, and media storage.

The next implementation stage is required for production gameplay: automatic queue pairing, assignment of batter/bowler, DM turn notifications and group tags, 50-second timers and 30/15/5 reminders, bowler timeout +6, full team squads and innings, lineups, Powerplay, rebat/shift/add, complete scoreboard/statistics/leaderboards, media playback and custom captions, and robust multi-group match handling.

Never share your bot token or commit it to GitHub.

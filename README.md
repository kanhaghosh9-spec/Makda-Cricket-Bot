# Elite Cricket Bot — Makda Cricket Bot

A Telegram group cricket game bot based on the nine supplied screenshots. This project extends the public starter repository while retaining its Python Telegram Bot + SQLite approach and owner/sudo model.

## Included

- Welcome menu with Solo, Team, Auction, Tournament, Mini App, Help and Cancel.
- Solo queue: `/joinsolo`, `/leavesolo`, `/forcestart`, `/teams`.
- Team registration: `/claimhost`, `/joina`, `/joinb`, `/startmatch`.
- Toss and innings setup: `/toss heads|tails`, `/batfirst`, `/bowlfirst`, `/captain A|B USER_ID`.
- Ball-by-ball secret batting/bowling choices, 0–6, 3-ball Solo overs, 6-ball Team overs, wickets, innings target, scoreboard and ball log.
- Private bowling input through bot DM.
- Auction registration, nomination, bidding and close.
- Tournament registration and team list.
- Media library commands and customizable media keys.
- Basic Telegram Mini App demo page in `miniapp/`.
- SQLite persistence and starter-schema migrations.

## Install

Python 3.10+ recommended.

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Set environment variables in your host (or load `.env` with your preferred dotenv runner):
- `BOT_TOKEN`: BotFather token
- `OWNER_ID`: your Telegram numeric user ID
- `DATABASE_PATH`: optional SQLite path
- `MINI_APP_URL`: public HTTPS URL to the hosted `miniapp/` directory

Run:

```bash
python bot.py
```

Add the bot to a group, make it admin if you want it to manage group messages, then send `/start` in a private chat so the bot can DM bowling turns.

## Basic flow

### Solo

1. Sudo/owner: `/startcricket solo 3` (three balls per over; change 3 to any over count 1–100).
2. Players: `/joinsolo`.
3. Host: `/forcestart`. One queued player starts a practice game against the bot placeholder; two or more starts a player-vs-player match.
4. Batter submits `/batting 0` through `/batting 6` in the group.
5. Assigned bowler submits `0` through `6` in the bot DM. Matching numbers dismiss the batter.

### Team

1. `/claimhost 5`
2. Players join with `/joina` or `/joinb`.
3. Host runs `/startmatch`, then `/toss heads` or `/toss tails`.
4. Host selects `/batfirst` or `/bowlfirst`.
5. Batter submits `/batting 0`–`/batting 6`; bowler sends 0–6 in DM.

## Media

Reply to a Telegram photo/video/animation with `/setmedia KEY`. Use `/media_keys` to list supported keys and `/showmedia KEY` to verify a stored item. Upload the screenshots' own approved video/photo assets to Telegram and save the returned file IDs using this command. No copyrighted broadcast footage is bundled.

## Important limitations / production checklist

- Solo single-player practice now uses a randomized 0–6 bot bowler. The two-player queue auto-starts after about 60 seconds once at least two players have joined.
- Automatic timed queue pairing, timeout penalties, auto captain/playing-XI selection, full over-end strike changes, extras, Powerplay, complete tournament bracket progression and real auction roster/team allocation are not implemented as full production workflows yet.
- Mini App is a standalone demo UI. Live match data/actions require a separately hosted authenticated API and Telegram Web App `initData` verification.
- Media keys are configurable storage slots; no media files are bundled.
- Use a persistent disk for SQLite in production. For multiple bot instances, move to PostgreSQL and use distributed locking.
- Test in a private test group before inviting players.

## Security

Never commit `.env`, bot tokens, Telegram user secrets, or database files. `OWNER_ID` should be set in the deployment environment.

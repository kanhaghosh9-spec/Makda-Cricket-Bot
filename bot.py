import logging
import random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, ContextTypes, filters
from config import BOT_TOKEN, MEDIA_KEYS, MINI_APP_URL
from database import init_db, connect
from permissions import is_owner, is_sudo, grant_sudo, revoke_sudo, is_host
from match import create_match, get_match, submit_choice, set_players, start_innings, set_match_status
from solo import join_solo, leave_solo, solo_teams, start_solo
from team import claim_host, join_team, team_list, begin_team_match, choose_toss, select_batting, captain
from scoreboard import render_scoreboard
from auction import open_auction, join_auction, nominate, bid, close_auction
from tournament import create_tournament, join_tournament, list_tournaments
from media import save_media, get_media
logging.basicConfig(level=logging.INFO)
log=logging.getLogger(__name__)

def main_keyboard():
    rows=[
      [InlineKeyboardButton("🎮 Solo Mode",callback_data="menu:solo"),InlineKeyboardButton("🏆 Team Mode",callback_data="menu:team")],
      [InlineKeyboardButton("🔨 Player Auction",callback_data="menu:auction"),InlineKeyboardButton("🏟 Auto Tournaments",callback_data="menu:tournament")],
      [InlineKeyboardButton("📱 App and Mini",callback_data="menu:mini"),InlineKeyboardButton("📖 Help",callback_data="menu:help")],
      [InlineKeyboardButton("❌ Cancel",callback_data="menu:cancel")]]
    return InlineKeyboardMarkup(rows)

async def send_saved_media(context, chat_id, key, fallback=None, caption=None):
    item=get_media(key)
    if item:
        cap=caption or item.get("caption")
        try:
            await context.bot.send_video(chat_id,item["file_id"],caption=cap) if key.endswith("video") or key=="toss_video" else await context.bot.send_photo(chat_id,item["file_id"],caption=cap)
            return
        except Exception:
            log.exception("Could not send saved media %s",key)
    if fallback:
        await context.bot.send_message(chat_id,fallback)

async def start(update:Update,context:ContextTypes.DEFAULT_TYPE):
    u=update.effective_user
    with connect() as con:
        con.execute("INSERT INTO registered_users(user_id,username,first_name) VALUES(?,?,?) ON CONFLICT(user_id) DO UPDATE SET username=excluded.username,first_name=excluded.first_name",
                    (u.id,u.username,u.first_name))
    await update.effective_message.reply_text("🏏 Welcome to Elite Cricket Bot!\nChoose a mode to continue.",reply_markup=main_keyboard())

async def menu_callback(update:Update,context:ContextTypes.DEFAULT_TYPE):
    q=update.callback_query;await q.answer()
    action=q.data.split(":",1)[1]
    if action=="solo":
        await q.edit_message_text("🏏 SOLO MODE\n3 balls per over · Normal rules\n/join solo queue\n/joinsolo · /leavesolo · /forcestart · /teams\nStart a match in this group with /startcricket solo 3",reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅ Main Menu",callback_data="menu:home")]]))
    elif action=="team":
        await q.edit_message_text("🏆 TEAM MODE\nClaim host with /claimhost 5\nPlayers: /joina and /joinb\nHost: /startmatch · /toss heads|tails · /batfirst or /bowlfirst",reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅ Main Menu",callback_data="menu:home")]]))
    elif action=="auction":
        await q.edit_message_text("🔨 PLAYER AUCTION\n/auctionopen · /auctionjoin · /nominate PLAYER · /bid AMOUNT · /auctionclose",reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅ Main Menu",callback_data="menu:home")]]))
    elif action=="tournament":
        await q.edit_message_text("🏟 AUTO TOURNAMENTS\n/create_tournament NAME · /tournament_join NAME\nTournament registrations and team lists are stored in SQLite.",reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅ Main Menu",callback_data="menu:home")]]))
    elif action=="mini":
        if MINI_APP_URL:
            await q.edit_message_text("Open the Elite Cricket Mini App:",reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("📱 Open Mini Elite",web_app=WebAppInfo(url=MINI_APP_URL))],[InlineKeyboardButton("⬅ Main Menu",callback_data="menu:home")]]))
        else:
            await q.edit_message_text("Set MINI_APP_URL to your hosted HTTPS miniapp URL, then restart the bot.",reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅ Main Menu",callback_data="menu:home")]]))
    elif action=="help":
        await q.edit_message_text("Use /help to see commands. Matches are group-based; bowling turns can be entered in bot DM.",reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅ Main Menu",callback_data="menu:home")]]))
    elif action=="cancel":
        await q.edit_message_text("Cancelled. Use /start to open the menu.")
    else:
        await q.edit_message_text("🏏 Welcome to Elite Cricket Bot!\nChoose a mode to continue.",reply_markup=main_keyboard())

async def help_cmd(update,context):
    await update.effective_message.reply_text(
      "🏏 ELITE CRICKET BOT COMMANDS\n"
      "Setup: /startcricket solo 3|6 or /startcricket team\n"
      "Solo: /joinsolo /leavesolo /forcestart /teams\n"
      "Team: /claimhost [overs] /joina /joinb /startmatch /toss heads|tails /batfirst /bowlfirst /captain A|B USER_ID\n"
      "Game: /score /batting 0-6 (group) /bowling 0-6 (DM)\n"
      "Auction: /auctionopen /auctionjoin /nominate PLAYER /bid AMOUNT /auctionclose\n"
      "Tournament: /create_tournament NAME /tournament_join NAME /tournaments\n"
      "Media: /setmedia KEY (reply to media) /showmedia KEY /media_keys\n"
      "Admin: /makda USER_ID /rmsudo USER_ID")
async def startcricket(update,context):
    user,chat=update.effective_user,update.effective_chat
    if chat.type=="private": await update.effective_message.reply_text("Start matches inside a group.");return
    if not is_sudo(user.id): await update.effective_message.reply_text("Owner or sudo permission required.");return
    if not context.args or context.args[0].lower() not in ("solo","team"):
        await update.effective_message.reply_text("Usage: /startcricket solo 3 | /startcricket solo 6 | /startcricket team");return
    mode=context.args[0].lower()
    if mode=="solo":
        if len(context.args)<2 or not context.args[1].isdigit() or not 1<=int(context.args[1])<=100:
            await update.effective_message.reply_text("Choose overs 1–100: /startcricket solo 3");return
        overs=int(context.args[1]); balls_per_over=3
    else: overs=5;balls_per_over=6
    create_match(chat.id,mode,user.id,overs,balls_per_over)
    await update.effective_message.reply_text(f"🏏 {mode.upper()} registration open · {overs} overs · {balls_per_over} balls/over.")
    if mode=="solo": await update.effective_message.reply_text("Join with /joinsolo. Use /forcestart to start early.")

async def joinsolo(update,context):
    if update.effective_chat.type=="private": await update.effective_message.reply_text("Join from the match group.");return
    r=join_solo(update.effective_chat.id,update.effective_user.id)
    await update.effective_message.reply_text(r["message"] if not r["ok"] else f"Added to Solo queue · {r['count']} player(s).")
    if r["ok"] and r["count"]>=2:
        await update.effective_message.reply_text("Two players joined. Match will auto-start in about 60 seconds; host can use /forcestart to start sooner.")
        context.application.create_task(auto_start_solo(context, update.effective_chat.id))


async def auto_start_solo(context, chat_id):
    import asyncio
    await asyncio.sleep(60)
    m=get_match(chat_id)
    players=solo_teams(chat_id)
    if m and m["mode"]=="solo" and m["status"] in ("registration","waiting") and len(players)>=2:
        start_solo(chat_id,m["host_id"],players[:2])
        await context.bot.send_message(chat_id,f"🏏 Auto-start! {players[0]} batting, {players[1]} bowling. Batter: /batting 0–6 · Bowler: send 0–6 in bot DM.")
        try:
            await context.bot.send_message(players[1],"You are bowling. Send a number 0–6 here in this DM.")
        except Exception:
            await context.bot.send_message(chat_id,"Bowler: open the bot DM and press Start before bowling.")

async def leavesolo(update,context):
    ok=leave_solo(update.effective_chat.id,update.effective_user.id)
    await update.effective_message.reply_text("You left the Solo queue." if ok else "You were not in the queue.")

async def forcestart(update,context):
    chat_id=update.effective_chat.id;m=get_match(chat_id)
    if not m or m["mode"]!="solo": await update.effective_message.reply_text("No Solo registration.");return
    if update.effective_user.id!=m["host_id"] and not is_sudo(update.effective_user.id):
        await update.effective_message.reply_text("Only host/admin can force start.");return
    players=solo_teams(chat_id)
    if not players: await update.effective_message.reply_text("Nobody joined. Join with /joinsolo.");return
    if len(players)==1:
        start_solo(chat_id,m["host_id"],players,bot_opponent=True)
        await update.effective_message.reply_text("🤖 Solo match started against the bot. The bot bowls a random 0–6; submit /batting 0–6.")
    else:
        start_solo(chat_id,m["host_id"],players[:2])
        await update.effective_message.reply_text(f"🏏 Match started: {players[0]} batting, {players[1]} bowling. Batter uses /batting 0–6; bowler sends 0–6 in DM.")
        try: await context.bot.send_message(players[1],"You are bowling. Send a number 0–6 here in this DM.")
        except Exception: await update.effective_message.reply_text("Bowler must open the bot DM and press Start before private bowling can work.")

async def teams_cmd(update,context):
    chat_id=update.effective_chat.id;m=get_match(chat_id)
    if not m: await update.effective_message.reply_text("No active match.");return
    with connect() as con:
        queued=[r["user_id"] for r in con.execute("SELECT user_id FROM solo_queue WHERE chat_id=? ORDER BY joined_at",(chat_id,))]
    squads=team_list(chat_id)
    await update.effective_message.reply_text(
      f"👥 TEAMS / QUEUE\nSolo queue: {', '.join(map(str,queued)) or 'empty'}\n"
      f"🅰 Team A ({len(squads['A'])}): {', '.join(map(str,squads['A'])) or 'no players yet'}\n"
      f"🅱 Team B ({len(squads['B'])}): {', '.join(map(str,squads['B'])) or 'no players yet'}")

async def score(update,context):
    await update.effective_message.reply_text(render_scoreboard(update.effective_chat.id))

async def batting(update,context):
    m=get_match(update.effective_chat.id)
    if not m or not m["batter_id"]: await update.effective_message.reply_text("No batter is assigned.");return
    if update.effective_user.id!=m["batter_id"]: await update.effective_message.reply_text("Only the assigned batter can submit.");return
    if not context.args or not context.args[0].isdigit() or not 0<=int(context.args[0])<=6:
        await update.effective_message.reply_text("Usage: /batting 0–6");return
    r=submit_choice(update.effective_chat.id,update.effective_user.id,int(context.args[0]))
    await resolve_result(update,context,r)

async def resolve_result(update,context,r):
    await update.effective_message.reply_text(r["message"])
    if r.get("resolved"):
        await update.effective_message.reply_text(render_scoreboard(update.effective_chat.id))
        if r.get("innings_done"):
            await finish_innings(update,context,r["match"])
        else:
            m=get_match(update.effective_chat.id)
            if m and m["bowler_id"]:
                try: await context.bot.send_message(m["bowler_id"],"🏏 New ball. Send your bowling number 0–6.")
                except Exception: pass

async def finish_innings(update,context,m):
    chat_id=update.effective_chat.id
    if m["innings"]==1 and m["mode"]=="team":
        batting="B" if m["batting_team"]=="A" else "A"
        squads=team_list(chat_id)
        if not squads[batting] or not squads[m["batting_team"]]:
            set_match_status(chat_id,"finished")
            await update.effective_message.reply_text("Innings complete. Add players to both teams to continue.");return
        start_innings(chat_id,squads[batting][0],squads[m["batting_team"]][0],2,m["score"]+1,batting)
        await update.effective_message.reply_text(f"🏁 Innings break. Target: {m['score']+1}. Team {batting} to chase.")
    else:
        set_match_status(chat_id,"finished")
        await update.effective_message.reply_text(f"🏆 MATCH FINISHED\nFinal score: {m['score']}/{m['wickets']}\nUse /score for scorecard.")

async def bowling_dm(update,context):
    if update.effective_chat.type!="private" or not update.effective_message.text:return
    text=update.effective_message.text.strip()
    if not text.isdigit():return
    value=int(text)
    if not 0<=value<=6:
        await update.effective_message.reply_text("Bowling number must be 0–6.");return
    uid=update.effective_user.id
    with connect() as con:
        rows=con.execute("SELECT chat_id FROM matches WHERE bowler_id=? AND status IN ('ready','waiting_choices')",(uid,)).fetchall()
    if not rows: await update.effective_message.reply_text("You are not assigned as active bowler.");return
    chat_id=rows[0]["chat_id"];r=submit_choice(chat_id,uid,value)
    await update.effective_message.reply_text("Your bowling choice is locked secretly." if r["ok"] else r["message"])
    if r.get("resolved"):
        await context.bot.send_message(chat_id,r["message"]+"\n"+render_scoreboard(chat_id))
        if r.get("innings_done"): await context.bot.send_message(chat_id,"🏁 Innings complete. Host/admin: use match controls.")
        else:
            m=get_match(chat_id)
            try: await context.bot.send_message(m["bowler_id"],"🏏 New ball. Send 0–6.")
            except Exception: pass

async def claimhost_cmd(update,context):
    overs=int(context.args[0]) if context.args and context.args[0].isdigit() else 5
    if not 1<=overs<=100: await update.effective_message.reply_text("Overs must be 1–100.");return
    ok,msg=claim_host(update.effective_chat.id,update.effective_user.id,overs)
    await update.effective_message.reply_text(msg)

async def join_a(update,context):
    ok,msg=join_team(update.effective_chat.id,update.effective_user.id,"A");await update.effective_message.reply_text(msg)
async def join_b(update,context):
    ok,msg=join_team(update.effective_chat.id,update.effective_user.id,"B");await update.effective_message.reply_text(msg)
async def startmatch_cmd(update,context):
    ok,msg=begin_team_match(update.effective_chat.id,update.effective_user.id);await update.effective_message.reply_text(msg)
    if ok: await send_saved_media(context,update.effective_chat.id,"toss_video","🪙 Pre-match toss!")
async def toss_cmd(update,context):
    if not context.args or context.args[0].lower() not in ("heads","tails"):
        await update.effective_message.reply_text("Usage: /toss heads or /toss tails");return
    ok,msg=choose_toss(update.effective_chat.id,update.effective_user.id,context.args[0]);await update.effective_message.reply_text(msg)
async def batfirst_cmd(update,context):
    ok,msg=select_batting(update.effective_chat.id,update.effective_user.id,True);await update.effective_message.reply_text(msg)
async def bowlfirst_cmd(update,context):
    ok,msg=select_batting(update.effective_chat.id,update.effective_user.id,False);await update.effective_message.reply_text(msg)
async def captain_cmd(update,context):
    if len(context.args)!=2 or not context.args[1].isdigit(): await update.effective_message.reply_text("Usage: /captain A|B USER_ID");return
    ok,msg=captain(update.effective_chat.id,update.effective_user.id,context.args[0],int(context.args[1]));await update.effective_message.reply_text(msg)

async def auctionopen_cmd(update,context):
    m=get_match(update.effective_chat.id)
    if m and m["host_id"]!=update.effective_user.id and not is_sudo(update.effective_user.id):
        await update.effective_message.reply_text("Only host/admin can open auction.");return
    await update.effective_message.reply_text(open_auction(update.effective_chat.id,update.effective_user.id))
async def auctionjoin_cmd(update,context):
    ok,msg=join_auction(update.effective_chat.id,update.effective_user.id);await update.effective_message.reply_text(msg)
async def nominate_cmd(update,context):
    ok,msg=nominate(update.effective_chat.id,update.effective_user.id," ".join(context.args));await update.effective_message.reply_text(msg)
async def bid_cmd(update,context):
    if not context.args or not context.args[0].isdigit(): await update.effective_message.reply_text("Usage: /bid AMOUNT");return
    ok,msg=bid(update.effective_chat.id,update.effective_user.id,int(context.args[0]));await update.effective_message.reply_text(msg)
async def auctionclose_cmd(update,context):
    ok,msg=close_auction(update.effective_chat.id,update.effective_user.id);await update.effective_message.reply_text(msg)

async def create_tournament_cmd(update,context):
    name=" ".join(context.args).strip()
    if not name: await update.effective_message.reply_text("Usage: /create_tournament NAME");return
    tid=create_tournament(update.effective_chat.id,update.effective_user.id,name)
    await update.effective_message.reply_text(f"🏟 Tournament created · ID {tid}. Register teams with /tournament_join TEAM_NAME.")
async def tournament_join_cmd(update,context):
    name=" ".join(context.args).strip()
    if not name: await update.effective_message.reply_text("Usage: /tournament_join TEAM_NAME");return
    rows=list_tournaments(update.effective_chat.id)
    if not rows: await update.effective_message.reply_text("No tournament. Create one first.");return
    ok,msg=join_tournament(rows[0]["id"],name,update.effective_user.id);await update.effective_message.reply_text(msg)
async def tournaments_cmd(update,context):
    rows=list_tournaments(update.effective_chat.id)
    await update.effective_message.reply_text("🏟 TOURNAMENTS\n"+"\n".join(f"#{r['id']} {r['name']} · {r['status']}" for r in rows) if rows else "No tournaments yet.")

async def sudo_grant(update,context):
    if not is_owner(update.effective_user.id): await update.effective_message.reply_text("Owner only.");return
    msg=update.effective_message.reply_to_message
    target=msg.from_user.id if msg else (int(context.args[0]) if context.args and context.args[0].isdigit() else None)
    if not target: await update.effective_message.reply_text("Reply to a user or use /makda USER_ID.");return
    grant_sudo(target);await update.effective_message.reply_text(f"Granted sudo access to {target}.")
async def rmsudo(update,context):
    if not is_owner(update.effective_user.id): await update.effective_message.reply_text("Owner only.");return
    msg=update.effective_message.reply_to_message
    target=msg.from_user.id if msg else (int(context.args[0]) if context.args and context.args[0].isdigit() else None)
    if not target: await update.effective_message.reply_text("Reply to a user or use /rmsudo USER_ID.");return
    revoke_sudo(target);await update.effective_message.reply_text(f"Revoked sudo access from {target}.")
async def setmedia_cmd(update,context):
    if not is_sudo(update.effective_user.id): await update.effective_message.reply_text("Owner/sudo permission required.");return
    if not context.args or context.args[0] not in MEDIA_KEYS: await update.effective_message.reply_text("Use /media_keys for valid keys.");return
    msg=update.effective_message.reply_to_message
    if not msg: await update.effective_message.reply_text("Reply to a photo/video/animation with /setmedia KEY.");return
    fid=msg.video.file_id if msg.video else (msg.animation.file_id if msg.animation else (msg.photo[-1].file_id if msg.photo else None))
    if not fid: await update.effective_message.reply_text("Reply to a photo, video, or animation.");return
    save_media(context.args[0],fid,msg.caption);await update.effective_message.reply_text(f"Saved media: {context.args[0]}")
async def showmedia_cmd(update,context):
    if not context.args: await update.effective_message.reply_text("Usage: /showmedia KEY");return
    item=get_media(context.args[0])
    if not item: await update.effective_message.reply_text("No media saved for that key.");return
    await update.effective_message.reply_document(item["file_id"],caption=item["caption"])
async def media_keys_cmd(update,context):
    await update.effective_message.reply_text("Media keys:\n"+", ".join(MEDIA_KEYS))

async def post_init(app):
    commands=[
      ("start","Open Elite Cricket Bot"),("help","Show commands"),("startcricket","Create a match"),
      ("joinsolo","Join Solo queue"),("leavesolo","Leave Solo queue"),("forcestart","Host starts Solo"),
      ("teams","Show squads"),("score","Live scoreboard"),("batting","Submit batting number"),
      ("claimhost","Claim Team Mode host"),("joina","Join Team A"),("joinb","Join Team B"),
      ("startmatch","Start Team match"),("toss","Make toss call"),("batfirst","Choose batting"),
      ("bowlfirst","Choose bowling"),("captain","Select captain"),("auctionopen","Open auction"),
      ("auctionjoin","Join auction"),("nominate","Nominate player"),("bid","Place bid"),
      ("auctionclose","Close bid"),("create_tournament","Create tournament"),
      ("tournament_join","Register team"),("tournaments","List tournaments"),
      ("setmedia","Save media"),("showmedia","Show media"),("media_keys","List media keys"),
      ("makda","Grant sudo"),("rmsudo","Revoke sudo")]
    from telegram import BotCommand
    await app.bot.set_my_commands([BotCommand(a,b) for a,b in commands])

def main():
    if not BOT_TOKEN: raise RuntimeError("Set BOT_TOKEN in environment.")
    init_db()
    app=Application.builder().token(BOT_TOKEN).post_init(post_init).build()
    handlers={
      "start":start,"help":help_cmd,"startcricket":startcricket,"joinsolo":joinsolo,"join":joinsolo,
      "leavesolo":leavesolo,"forcestart":forcestart,"teams":teams_cmd,"score":score,"batting":batting,
      "claimhost":claimhost_cmd,"joina":join_a,"joinb":join_b,"startmatch":startmatch_cmd,
      "toss":toss_cmd,"batfirst":batfirst_cmd,"bowlfirst":bowlfirst_cmd,"captain":captain_cmd,
      "auctionopen":auctionopen_cmd,"auctionjoin":auctionjoin_cmd,"nominate":nominate_cmd,"bid":bid_cmd,
      "auctionclose":auctionclose_cmd,"create_tournament":create_tournament_cmd,
      "tournament_join":tournament_join_cmd,"tournaments":tournaments_cmd,
      "makda":sudo_grant,"makdi":sudo_grant,"rmsudo":rmsudo,"setmedia":setmedia_cmd,
      "showmedia":showmedia_cmd,"media_keys":media_keys_cmd}
    for cmd,cb in handlers.items(): app.add_handler(CommandHandler(cmd,cb))
    app.add_handler(CallbackQueryHandler(menu_callback,pattern=r"^menu:"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND,bowling_dm))
    log.info("Elite Cricket Bot starting")
    app.run_polling()

if __name__=="__main__":
    main()

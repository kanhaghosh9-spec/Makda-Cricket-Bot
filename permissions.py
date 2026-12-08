from config import OWNER_ID
from database import connect

def is_owner(uid):
    return OWNER_ID != 0 and uid == OWNER_ID

def is_sudo(uid):
    if is_owner(uid):
        return True
    with connect() as con:
        return con.execute("SELECT 1 FROM sudo_users WHERE user_id=?", (uid,)).fetchone() is not None

def grant_sudo(uid):
    with connect() as con:
        con.execute("INSERT OR IGNORE INTO sudo_users(user_id) VALUES(?)", (uid,))

def revoke_sudo(uid):
    with connect() as con:
        con.execute("DELETE FROM sudo_users WHERE user_id=?", (uid,))

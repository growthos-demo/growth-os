"""SQLite store for the MEDINTEL pipeline and lead lists."""
import os, sqlite3, time

DB_PATH = os.environ.get("MEDINTEL_DB", "/tmp/medintel.db")

STAGES = [
    ("new", "New"), ("researched", "Researched"), ("qualified", "Qualified"),
    ("contacted", "Contacted"), ("meeting", "Meeting"), ("proposal", "Proposal"),
    ("negotiation", "Negotiation"), ("won", "Won"), ("lost", "Lost"),
]
STAGE_KEYS = [k for k, _ in STAGES]
STAGE_LABELS = dict(STAGES)


def _conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def init():
    with _conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS pipeline(
          company_id INTEGER PRIMARY KEY,
          stage TEXT NOT NULL DEFAULT 'new',
          updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS lead_lists(
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          name TEXT NOT NULL,
          created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS lead_list_items(
          list_id INTEGER NOT NULL,
          company_id INTEGER NOT NULL,
          tags TEXT NOT NULL DEFAULT '',
          added_at TEXT NOT NULL,
          PRIMARY KEY(list_id, company_id)
        );
        """)


def pipeline():
    with _conn() as c:
        rows = c.execute("SELECT company_id, stage, updated_at FROM pipeline").fetchall()
    return {r["company_id"]: {"stage": r["stage"], "updated_at": r["updated_at"]} for r in rows}


def add_to_pipeline(cid, stage="new"):
    if stage not in STAGE_KEYS:
        stage = "new"
    with _conn() as c:
        c.execute(
            "INSERT INTO pipeline(company_id, stage, updated_at) VALUES(?,?,?) "
            "ON CONFLICT(company_id) DO UPDATE SET stage=excluded.stage, updated_at=excluded.updated_at",
            (int(cid), stage, _now()),
        )


def move_stage(cid, stage):
    if stage not in STAGE_KEYS:
        raise ValueError("unknown stage")
    add_to_pipeline(cid, stage)


def remove_from_pipeline(cid):
    with _conn() as c:
        c.execute("DELETE FROM pipeline WHERE company_id=?", (int(cid),))


def seed_if_empty(company_ids):
    """Put a few real companies in New so a fresh board is not blank.
    Only runs when the pipeline table has no rows."""
    with _conn() as c:
        n = c.execute("SELECT COUNT(*) n FROM pipeline").fetchone()["n"]
    if n:
        return
    for cid in company_ids:
        add_to_pipeline(cid, "new")


def lists():
    with _conn() as c:
        ls = c.execute("SELECT id, name, created_at FROM lead_lists ORDER BY id DESC").fetchall()
        out = []
        for l in ls:
            n = c.execute("SELECT COUNT(*) n FROM lead_list_items WHERE list_id=?", (l["id"],)).fetchone()["n"]
            out.append({"id": l["id"], "name": l["name"], "created_at": l["created_at"], "count": n})
    return out


def create_list(name):
    with _conn() as c:
        cur = c.execute("INSERT INTO lead_lists(name, created_at) VALUES(?,?)",
                        (name.strip()[:80] or "قايمة", _now()))
        return cur.lastrowid


def delete_list(lid):
    with _conn() as c:
        c.execute("DELETE FROM lead_list_items WHERE list_id=?", (int(lid),))
        c.execute("DELETE FROM lead_lists WHERE id=?", (int(lid),))


def get_list(lid):
    with _conn() as c:
        l = c.execute("SELECT id, name, created_at FROM lead_lists WHERE id=?", (int(lid),)).fetchone()
        if not l:
            return None
        items = c.execute(
            "SELECT company_id, tags, added_at FROM lead_list_items WHERE list_id=? ORDER BY added_at DESC",
            (int(lid),)).fetchall()
    return {"id": l["id"], "name": l["name"], "created_at": l["created_at"],
            "items": [{"company_id": i["company_id"], "tags": i["tags"], "added_at": i["added_at"]} for i in items]}


def list_add(lid, cid, tags=""):
    with _conn() as c:
        c.execute(
            "INSERT INTO lead_list_items(list_id, company_id, tags, added_at) VALUES(?,?,?,?) "
            "ON CONFLICT(list_id, company_id) DO UPDATE SET tags=excluded.tags",
            (int(lid), int(cid), (tags or "").strip()[:120], _now()))


def list_remove(lid, cid):
    with _conn() as c:
        c.execute("DELETE FROM lead_list_items WHERE list_id=? AND company_id=?", (int(lid), int(cid)))


init()

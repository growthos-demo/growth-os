"""Storage for the MEDINTEL pipeline and lead lists.

Backend is Turso (hosted SQLite) when TURSO_DATABASE_URL + TURSO_AUTH_TOKEN are
set, otherwise a local SQLite file for development. The Turso path talks to the
HTTP API with the standard library, so no extra dependency is needed on deploy.
"""
import json, os, sqlite3, time, urllib.error, urllib.request

DB_PATH = os.environ.get("MEDINTEL_DB", "/tmp/medintel.db")
TURSO_URL = (os.environ.get("TURSO_DATABASE_URL") or "").strip()
TURSO_TOKEN = (os.environ.get("TURSO_AUTH_TOKEN") or "").strip()

STAGES = [
    ("new", "New"), ("researched", "Researched"), ("qualified", "Qualified"),
    ("contacted", "Contacted"), ("meeting", "Meeting"), ("proposal", "Proposal"),
    ("negotiation", "Negotiation"), ("won", "Won"), ("lost", "Lost"),
]
STAGE_KEYS = [k for k, _ in STAGES]
STAGE_LABELS = dict(STAGES)


def backend_name():
    return "turso" if (TURSO_URL and TURSO_TOKEN) else "sqlite"


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


# ----------------------------------------------------------------- Turso HTTP

def _http_url():
    u = TURSO_URL
    if u.startswith("libsql://"):
        u = "https://" + u[len("libsql://"):]
    if u.startswith("http://"):
        u = "https://" + u[len("http://"):]
    return u.rstrip("/") + "/v2/pipeline"


def _arg(v):
    if v is None:
        return {"type": "null"}
    if isinstance(v, bool):
        return {"type": "integer", "value": "1" if v else "0"}
    if isinstance(v, int):
        return {"type": "integer", "value": str(v)}
    if isinstance(v, float):
        return {"type": "float", "value": v}
    return {"type": "text", "value": str(v)}


def _decode(cell):
    if cell is None:
        return None
    t = cell.get("type")
    v = cell.get("value")
    if t == "null":
        return None
    if t == "integer":
        return int(v)
    if t == "float":
        return float(v)
    return v


def _turso(stmts):
    """Run several (sql, args) statements in one pipeline call."""
    reqs = [{"type": "execute", "stmt": {"sql": sql, "args": [_arg(a) for a in args]}} for sql, args in stmts]
    reqs.append({"type": "close"})
    body = json.dumps({"requests": reqs}).encode("utf-8")
    req = urllib.request.Request(_http_url(), data=body, method="POST")
    req.add_header("Authorization", "Bearer " + TURSO_TOKEN)
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=20) as r:
        payload = json.loads(r.read().decode("utf-8"))
    out = []
    for res in payload.get("results", []):
        if res.get("type") != "ok":
            raise RuntimeError("turso error: %s" % json.dumps(res)[:300])
        r0 = res.get("response") or {}
        if r0.get("type") != "execute":
            continue
        result = r0.get("result") or {}
        cols = [c.get("name") for c in result.get("cols", [])]
        rows = []
        for raw in result.get("rows", []):
            rows.append({cols[i]: _decode(cell) for i, cell in enumerate(raw)})
        out.append({"rows": rows, "affected": result.get("affected_row_count", 0)})
    return out


# -------------------------------------------------------------------- SQLite

def _sqlite(stmts):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    out = []
    try:
        for sql, args in stmts:
            cur = conn.execute(sql, args)
            rows = [dict(r) for r in cur.fetchall()] if cur.description else []
            out.append({"rows": rows, "affected": cur.rowcount})
        conn.commit()
    finally:
        conn.close()
    return out


def _run(stmts):
    return _turso(stmts) if backend_name() == "turso" else _sqlite(stmts)


def _one(sql, args=()):
    res = _run([(sql, list(args))])
    rows = res[0]["rows"] if res else []
    return rows[0] if rows else None


def _all(sql, args=()):
    res = _run([(sql, list(args))])
    return res[0]["rows"] if res else []


# --------------------------------------------------------------------- schema

DDL = """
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
"""


def init():
    for stmt in [s.strip() for s in DDL.split(";") if s.strip()]:
        _run([(stmt, [])])


# ----------------------------------------------------------------- operations

def pipeline():
    rows = _all("SELECT company_id, stage, updated_at FROM pipeline")
    return {int(r["company_id"]): {"stage": r["stage"], "updated_at": r["updated_at"]} for r in rows}


def add_to_pipeline(cid, stage="new"):
    if stage not in STAGE_KEYS:
        stage = "new"
    _run([("INSERT INTO pipeline(company_id, stage, updated_at) VALUES(?,?,?) "
           "ON CONFLICT(company_id) DO UPDATE SET stage=excluded.stage, updated_at=excluded.updated_at",
           [int(cid), stage, _now()])])


def move_stage(cid, stage):
    if stage not in STAGE_KEYS:
        raise ValueError("unknown stage")
    add_to_pipeline(cid, stage)


def remove_from_pipeline(cid):
    _run([("DELETE FROM pipeline WHERE company_id=?", [int(cid)])])


def seed_if_empty(company_ids):
    row = _one("SELECT COUNT(*) AS n FROM pipeline")
    if row and int(row["n"] or 0):
        return
    for cid in company_ids:
        add_to_pipeline(cid, "new")


def lists():
    rows = _all("SELECT id, name, created_at FROM lead_lists ORDER BY id DESC")
    out = []
    for r in rows:
        n = _one("SELECT COUNT(*) AS n FROM lead_list_items WHERE list_id=?", [int(r["id"])])
        out.append({"id": int(r["id"]), "name": r["name"], "created_at": r["created_at"],
                    "count": int(n["n"] or 0) if n else 0})
    return out


def create_list(name):
    clean = (name or "").strip()[:80] or "قايمة"
    row = _one("INSERT INTO lead_lists(name, created_at) VALUES(?,?) RETURNING id", [clean, _now()])
    return int(row["id"]) if row else None


def delete_list(lid):
    _run([("DELETE FROM lead_list_items WHERE list_id=?", [int(lid)]),
          ("DELETE FROM lead_lists WHERE id=?", [int(lid)])])


def get_list(lid):
    l = _one("SELECT id, name, created_at FROM lead_lists WHERE id=?", [int(lid)])
    if not l:
        return None
    items = _all("SELECT company_id, tags, added_at FROM lead_list_items WHERE list_id=? ORDER BY added_at DESC",
                 [int(lid)])
    return {"id": int(l["id"]), "name": l["name"], "created_at": l["created_at"],
            "items": [{"company_id": int(i["company_id"]), "tags": i["tags"], "added_at": i["added_at"]}
                      for i in items]}


def list_add(lid, cid, tags=""):
    _run([("INSERT INTO lead_list_items(list_id, company_id, tags, added_at) VALUES(?,?,?,?) "
           "ON CONFLICT(list_id, company_id) DO UPDATE SET tags=excluded.tags",
           [int(lid), int(cid), (tags or "").strip()[:120], _now()])])


def list_remove(lid, cid):
    _run([("DELETE FROM lead_list_items WHERE list_id=? AND company_id=?", [int(lid), int(cid)])])


init()

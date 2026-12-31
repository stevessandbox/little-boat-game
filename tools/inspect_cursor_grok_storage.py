#!/usr/bin/env python3
"""Read-only Cursor/Grok SQLite storage inspection.

Never prints record values. Never writes to application databases.
"""
from __future__ import annotations

import json
import os
import sqlite3
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

USER_PROFILE = Path(os.environ.get("USERPROFILE", r"C:\Users\Kuro Gaming"))
CURSOR_GLOBAL = USER_PROFILE / r"AppData\Roaming\Cursor\User\globalStorage"
CURSOR_STATE = CURSOR_GLOBAL / "state.vscdb"
GROK_SESSIONS = USER_PROFILE / r".grok\agent-host-daemon\sessions"
GROK_DAEMON = USER_PROFILE / r".grok\agent-host-daemon"


def gb(n: int | float | None) -> float:
    return round((n or 0) / (1024 ** 3), 3)


def mb(n: int | float | None) -> float:
    return round((n or 0) / (1024 ** 2), 2)


def file_info(path: Path) -> dict:
    info = {"path": str(path), "exists": path.exists()}
    if not path.exists():
        return info
    st = path.stat()
    info.update(
        {
            "bytes": st.st_size,
            "gb": gb(st.st_size),
            "mb": mb(st.st_size),
            "mtime": datetime.fromtimestamp(st.st_mtime).isoformat(sep=" ", timespec="seconds"),
            "ctime": datetime.fromtimestamp(st.st_ctime).isoformat(sep=" ", timespec="seconds"),
        }
    )
    return info


def sidecar_info(db_path: Path) -> dict:
    return {
        "db": file_info(db_path),
        "wal": file_info(Path(str(db_path) + "-wal")),
        "shm": file_info(Path(str(db_path) + "-shm")),
    }


def connect_ro(db_path: Path) -> sqlite3.Connection:
    uri = "file:" + str(db_path).replace("\\", "/") + "?mode=ro"
    con = sqlite3.connect(uri, uri=True, timeout=60)
    con.execute("PRAGMA query_only=ON")
    con.execute("PRAGMA temp_store=MEMORY")
    return con


def pragma_map(con: sqlite3.Connection) -> dict:
    out = {}
    for name in (
        "page_size",
        "page_count",
        "freelist_count",
        "journal_mode",
        "user_version",
        "schema_version",
        "encoding",
        "auto_vacuum",
    ):
        try:
            out[name] = con.execute(f"PRAGMA {name}").fetchone()[0]
        except Exception as exc:
            out[name] = f"ERR:{type(exc).__name__}"
    page_size = out.get("page_size") or 0
    page_count = out.get("page_count") or 0
    freelist = out.get("freelist_count") or 0
    if isinstance(page_size, int) and isinstance(page_count, int):
        out["allocated_bytes"] = page_size * page_count
        out["allocated_gb"] = gb(page_size * page_count)
    if isinstance(page_size, int) and isinstance(freelist, int):
        out["freelist_bytes"] = page_size * freelist
        out["freelist_gb"] = gb(page_size * freelist)
        if isinstance(page_count, int) and page_count:
            out["freelist_pct"] = round(100.0 * freelist / page_count, 3)
    return out


def list_schema(con: sqlite3.Connection) -> list[dict]:
    rows = con.execute(
        "SELECT type, name, tbl_name, sql FROM sqlite_master ORDER BY type, name"
    ).fetchall()
    return [
        {"type": r[0], "name": r[1], "tbl_name": r[2], "sql": r[3]}
        for r in rows
        if r[1] and not str(r[1]).startswith("sqlite_")
    ]


def dbstat_sizes(con: sqlite3.Connection) -> dict:
    try:
        rows = con.execute(
            "SELECT name, SUM(pgsize) AS bytes, COUNT(*) AS pages FROM dbstat GROUP BY name ORDER BY bytes DESC"
        ).fetchall()
        return {
            "available": True,
            "objects": [
                {"name": n, "bytes": int(b or 0), "gb": gb(b), "mb": mb(b), "pages": int(p or 0)}
                for n, b, p in rows
            ],
        }
    except Exception as exc:
        return {"available": False, "error": f"{type(exc).__name__}: {exc}"}


def table_columns(con: sqlite3.Connection, table: str) -> list[str]:
    return [r[1] for r in con.execute(f"PRAGMA table_info({quote_ident(table)})")]


def quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def row_count(con: sqlite3.Connection, table: str) -> int | str:
    try:
        return int(con.execute(f"SELECT COUNT(*) FROM {quote_ident(table)}").fetchone()[0])
    except Exception as exc:
        return f"ERR:{type(exc).__name__}"


def payload_expr(columns: list[str]) -> str | None:
    parts = []
    for col in columns:
        parts.append(f"IFNULL(LENGTH(CAST({quote_ident(col)} AS BLOB)), 0)")
    if not parts:
        return None
    return " + ".join(parts)


def key_category(key: str | None) -> str:
    if key is None:
        return "<null>"
    text = str(key)
    if ":" in text:
        parts = text.split(":")
        if parts[0] in {"agentKv", "bubbleId", "checkpointId", "composerData", "composerChat", "messageRequestContext"}:
            if len(parts) >= 2 and parts[0] == "agentKv":
                return f"agentKv:{parts[1]}"
            return parts[0]
        return parts[0]
    if "/" in text:
        return text.split("/", 1)[0]
    if len(text) > 48:
        return text[:48] + "…"
    return text


def redact_key(key: str | None) -> str:
    if key is None:
        return "<null>"
    text = str(key)
    if len(text) <= 96:
        return text
    return text[:80] + "…"


def inspect_kv_table(con: sqlite3.Connection, table: str, key_col: str, value_col: str) -> dict:
    t0 = time.time()
    total_rows = 0
    total_bytes = 0
    cats: dict[str, dict] = defaultdict(lambda: {"rows": 0, "bytes": 0, "max_bytes": 0})
    largest = []
    sql = (
        f"SELECT {quote_ident(key_col)}, "
        f"IFNULL(LENGTH(CAST({quote_ident(key_col)} AS BLOB)),0) + "
        f"IFNULL(LENGTH(CAST({quote_ident(value_col)} AS BLOB)),0) "
        f"FROM {quote_ident(table)}"
    )
    for key, nbytes in con.execute(sql):
        nbytes = int(nbytes or 0)
        total_rows += 1
        total_bytes += nbytes
        cat = key_category(key if isinstance(key, str) else (key.decode("utf-8", "replace") if isinstance(key, (bytes, bytearray)) else str(key)))
        bucket = cats[cat]
        bucket["rows"] += 1
        bucket["bytes"] += nbytes
        if nbytes > bucket["max_bytes"]:
            bucket["max_bytes"] = nbytes
        largest.append((nbytes, redact_key(key if isinstance(key, str) else str(key)), cat))
        if len(largest) > 400:
            largest = sorted(largest, reverse=True)[:40]
    largest = sorted(largest, reverse=True)[:25]
    cat_rows = []
    for name, bucket in cats.items():
        cat_rows.append(
            {
                "category": name,
                "rows": bucket["rows"],
                "bytes": bucket["bytes"],
                "gb": gb(bucket["bytes"]),
                "mb": mb(bucket["bytes"]),
                "max_mb": mb(bucket["max_bytes"]),
            }
        )
    cat_rows.sort(key=lambda x: x["bytes"], reverse=True)
    top_share = 0
    if total_bytes:
        top_share = round(100.0 * sum(item[0] for item in largest[:10]) / total_bytes, 2)
    return {
        "table": table,
        "rows": total_rows,
        "payload_bytes": total_bytes,
        "payload_gb": gb(total_bytes),
        "elapsed_sec": round(time.time() - t0, 1),
        "categories": cat_rows,
        "largest_records": [
            {"bytes": n, "mb": mb(n), "category": cat, "key_redacted": key}
            for n, key, cat in largest
        ],
        "top10_share_pct": top_share,
    }


def inspect_generic_table(con: sqlite3.Connection, table: str) -> dict:
    cols = table_columns(con, table)
    info = {"table": table, "columns": cols, "rows": row_count(con, table)}
    expr = payload_expr(cols)
    if not expr:
        return info
    t0 = time.time()
    try:
        total = con.execute(f"SELECT SUM({expr}) FROM {quote_ident(table)}").fetchone()[0]
        info["payload_bytes"] = int(total or 0)
        info["payload_gb"] = gb(total)
        info["payload_mb"] = mb(total)
    except Exception as exc:
        info["payload_error"] = f"{type(exc).__name__}: {exc}"
    # Largest rows by total payload length; emit only lengths and a non-content key if present.
    key_col = None
    for candidate in ("key", "id", "session_id", "sessionId", "composerId", "name"):
        if candidate in cols:
            key_col = candidate
            break
    try:
        order_sql = f"SELECT {expr} AS nbytes"
        if key_col:
            order_sql += f", {quote_ident(key_col)}"
        order_sql += f" FROM {quote_ident(table)} ORDER BY nbytes DESC LIMIT 15"
        largest = []
        for row in con.execute(order_sql):
            item = {"bytes": int(row[0] or 0), "mb": mb(row[0])}
            if key_col:
                raw = row[1]
                if isinstance(raw, (bytes, bytearray)):
                    item["key_redacted"] = f"<blob key {len(raw)} bytes>"
                else:
                    item["key_redacted"] = redact_key(None if raw is None else str(raw))
                    item["category"] = key_category(None if raw is None else str(raw))
            largest.append(item)
        info["largest_records"] = largest
    except Exception as exc:
        info["largest_error"] = f"{type(exc).__name__}: {exc}"
    info["elapsed_sec"] = round(time.time() - t0, 1)
    return info


def inspect_database(db_path: Path) -> dict:
    result = {"sidecars": sidecar_info(db_path)}
    if not db_path.exists():
        result["error"] = "database file missing"
        return result
    t0 = time.time()
    try:
        con = connect_ro(db_path)
    except Exception as exc:
        result["error"] = f"open failed: {type(exc).__name__}: {exc}"
        return result
    try:
        result["pragmas"] = pragma_map(con)
        result["schema"] = list_schema(con)
        result["dbstat"] = dbstat_sizes(con)
        tables = [s["name"] for s in result["schema"] if s["type"] == "table"]
        table_reports = []
        for table in tables:
            cols = table_columns(con, table)
            if table in {"ItemTable", "cursorDiskKV"} and "key" in cols and "value" in cols:
                table_reports.append(inspect_kv_table(con, table, "key", "value"))
            elif "key" in cols and "value" in cols:
                table_reports.append(inspect_kv_table(con, table, "key", "value"))
            else:
                table_reports.append(inspect_generic_table(con, table))
        result["tables"] = table_reports
        result["elapsed_sec"] = round(time.time() - t0, 1)
    except Exception as exc:
        result["error"] = f"inspect failed: {type(exc).__name__}: {exc}"
    finally:
        con.close()
    return result


def folder_size(path: Path) -> dict:
    total = 0
    files = 0
    if not path.exists():
        return {"path": str(path), "exists": False, "bytes": 0, "gb": 0}
    for root, dirs, filenames in os.walk(path):
        # skip reparse points
        dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(root, d))]
        for name in filenames:
            fp = Path(root) / name
            try:
                total += fp.stat().st_size
                files += 1
            except OSError:
                pass
    return {"path": str(path), "exists": True, "bytes": total, "gb": gb(total), "files": files}


def inspect_cursor() -> dict:
    roaming = USER_PROFILE / r"AppData\Roaming\Cursor"
    user = roaming / "User"
    associated = {
        "roaming_cursor": folder_size(roaming),
        "workspaceStorage": folder_size(user / "workspaceStorage"),
        "globalStorage": folder_size(CURSOR_GLOBAL),
        "history": folder_size(user / "History"),
        "cachedData": folder_size(roaming / "CachedData"),
        "conversation_search": sidecar_info(CURSOR_GLOBAL / "conversation-search.db"),
    }
    extra_dbs = []
    search_db = CURSOR_GLOBAL / "conversation-search.db"
    if search_db.exists():
        extra_dbs.append({"name": "conversation-search.db", "inspect": inspect_database(search_db)})
    return {
        "state_vscdb": inspect_database(CURSOR_STATE),
        "associated": associated,
        "extra_databases": extra_dbs,
    }


def inspect_grok() -> dict:
    sessions = []
    if GROK_SESSIONS.exists():
        for child in sorted(GROK_SESSIONS.iterdir()):
            db = child / "session.sqlite"
            if child.is_dir() and db.exists():
                sessions.append(
                    {
                        "session_id": child.name,
                        "folder": folder_size(child),
                        "inspect": inspect_database(db),
                    }
                )
    sessions.sort(key=lambda s: s["folder"].get("bytes", 0), reverse=True)
    daemon_db = GROK_DAEMON / "data.sqlite"
    return {
        "sessions_root": folder_size(GROK_SESSIONS),
        "daemon_root": folder_size(GROK_DAEMON),
        "daemon_data_sqlite": inspect_database(daemon_db) if daemon_db.exists() else None,
        "session_count": len(sessions),
        "sessions": sessions,
    }


def main() -> int:
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("cursor_grok_inspect.json")
    started = datetime.now().isoformat(sep=" ", timespec="seconds")
    payload = {
        "started": started,
        "python": sys.version,
        "sqlite": sqlite3.sqlite_version,
        "cursor": inspect_cursor(),
        "grok": inspect_grok(),
        "finished": datetime.now().isoformat(sep=" ", timespec="seconds"),
    }
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"WROTE {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

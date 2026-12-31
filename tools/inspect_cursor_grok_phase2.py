#!/usr/bin/env python3
"""Phase 2 read-only blob/duplication inspection for Cursor and Grok.

Never prints record values, prompts, or conversation text.
Never writes to application databases.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

USER_PROFILE = Path(os.environ.get("USERPROFILE", r"C:\Users\Kuro Gaming"))
CURSOR_STATE = USER_PROFILE / r"AppData\Roaming\Cursor\User\globalStorage\state.vscdb"
GROK_SESSIONS = USER_PROFILE / r".grok\agent-host-daemon\sessions"
HEX64 = re.compile(rb"[0-9a-f]{64}")
HEX64_TEXT = re.compile(r"[0-9a-f]{64}")


def gb(n):
    return round((n or 0) / (1024 ** 3), 3)


def mb(n):
    return round((n or 0) / (1024 ** 2), 2)


def connect_ro(path: Path) -> sqlite3.Connection:
    uri = "file:" + str(path).replace("\\", "/") + "?mode=ro"
    con = sqlite3.connect(uri, uri=True, timeout=60)
    con.execute("PRAGMA query_only=ON")
    return con


def as_bytes(value) -> bytes:
    if value is None:
        return b""
    if isinstance(value, bytes):
        return value
    if isinstance(value, str):
        return value.encode("utf-8", "replace")
    return bytes(value)


def magic_kind(data: bytes) -> str:
    if not data:
        return "empty"
    if data.startswith(b"\x1f\x8b"):
        return "gzip"
    if data.startswith(b"\x28\xb5\x2f\xfd"):
        return "zstd"
    if data.startswith(b"PK\x03\x04"):
        return "zip"
    if data[:1] in (b"{", b"["):
        return "json-text"
    if data.startswith(b"\x78\x01") or data.startswith(b"\x78\x9c") or data.startswith(b"\x78\xda"):
        return "zlib"
    # printable utf-8?
    sample = data[:64]
    if all(32 <= b < 127 or b in (9, 10, 13) for b in sample):
        return "ascii-text"
    return "binary"


def json_shape(data: bytes, depth: int = 0):
    try:
        text = data.decode("utf-8")
        obj = json.loads(text)
    except Exception:
        return None
    return _shape(obj, depth)


def _shape(obj, depth: int):
    if depth > 2:
        return type(obj).__name__
    if isinstance(obj, dict):
        out = {}
        for i, (k, v) in enumerate(obj.items()):
            if i >= 40:
                out["…"] = f"{len(obj) - 40} more keys"
                break
            out[str(k)] = _shape(v, depth + 1)
        return out
    if isinstance(obj, list):
        if not obj:
            return ["<empty list>"]
        return [f"list[{len(obj)}]", _shape(obj[0], depth + 1)]
    if isinstance(obj, str):
        return f"str(len={len(obj)})"
    return type(obj).__name__


def key_parts(key: str) -> dict:
    parts = key.split(":")
    info = {"prefix": parts[0] if parts else key, "n_parts": len(parts)}
    if key.startswith("agentKv:blob:") and len(parts) >= 3:
        info["kind"] = "agentKv:blob"
        info["id"] = parts[2]
    elif key.startswith("checkpointId:") and len(parts) >= 3:
        info["kind"] = "checkpointId"
        info["composer"] = parts[1]
        info["id"] = parts[2]
    elif key.startswith("bubbleId:") and len(parts) >= 3:
        info["kind"] = "bubbleId"
        info["composer"] = parts[1]
        info["id"] = parts[2]
    elif key.startswith("composerConvHeaders:"):
        info["kind"] = "composerConvHeaders"
        info["id"] = parts[1] if len(parts) > 1 else ""
    elif key.startswith("composerData:"):
        info["kind"] = "composerData"
        info["id"] = parts[1] if len(parts) > 1 else ""
    elif key.startswith("agentHost:"):
        info["kind"] = "agentHost"
        info["subtype"] = parts[1] if len(parts) > 1 else ""
    else:
        info["kind"] = parts[0]
    return info


def ts_iso(ms):
    if not ms:
        return None
    try:
        if ms > 10**12:
            return datetime.fromtimestamp(ms / 1000).isoformat(sep=" ", timespec="seconds")
        return datetime.fromtimestamp(ms).isoformat(sep=" ", timespec="seconds")
    except Exception:
        return str(ms)


def inspect_cursor_headers(con) -> dict:
    rows = con.execute(
        "SELECT composerId, workspaceId, createdAt, lastUpdatedAt, isArchived, isSubagent, checkpointAt, length(value) FROM composerHeaders"
    ).fetchall()
    archived = sum(1 for r in rows if r[4])
    subagents = sum(1 for r in rows if r[5])
    return {
        "rows": len(rows),
        "archived": archived,
        "subagents": subagents,
        "headers": [
            {
                "composerId": r[0],
                "workspaceId": r[1],
                "createdAt": ts_iso(r[2]),
                "lastUpdatedAt": ts_iso(r[3]),
                "isArchived": bool(r[4]),
                "isSubagent": bool(r[5]),
                "checkpointAt": ts_iso(r[6]),
                "value_bytes": r[7] or 0,
            }
            for r in rows
        ],
    }


def analyze_kv(con, table: str, label: str) -> dict:
    t0 = time.time()
    cats = defaultdict(lambda: {
        "rows": 0,
        "bytes": 0,
        "magic": Counter(),
        "size_buckets": Counter(),
        "json_ok": 0,
        "content_address_match": 0,
        "content_address_mismatch": 0,
        "content_address_checked": 0,
    })
    blob_hashes = {}  # hash -> size
    blob_sha_mismatch_examples = 0
    refs_by_source = defaultdict(set)  # source category -> set of blob hashes
    composers = defaultdict(lambda: {
        "blob_refs": set(),
        "checkpoint_rows": 0,
        "checkpoint_bytes": 0,
        "bubble_rows": 0,
        "bubble_bytes": 0,
        "checkpoint_hashes": Counter(),
        "bubble_hashes": Counter(),
    })
    checkpoint_value_hashes = Counter()
    bubble_value_hashes = Counter()
    sample_shapes = {}
    agenthost_subtypes = Counter()
    key_structure = Counter()

    sql = f'SELECT key, value FROM "{table}"'
    for key, value in con.execute(sql):
        key = key or ""
        data = as_bytes(value)
        nbytes = len(data)
        info = key_parts(key)
        kind = info["kind"]
        bucket = cats[kind]
        bucket["rows"] += 1
        bucket["bytes"] += nbytes
        kind_magic = magic_kind(data)
        bucket["magic"][kind_magic] += 1
        if nbytes < 1024:
            bucket["size_buckets"]["<1KB"] += 1
        elif nbytes < 16 * 1024:
            bucket["size_buckets"]["1-16KB"] += 1
        elif nbytes < 256 * 1024:
            bucket["size_buckets"]["16-256KB"] += 1
        elif nbytes < 1024 * 1024:
            bucket["size_buckets"]["256KB-1MB"] += 1
        else:
            bucket["size_buckets"][">=1MB"] += 1
        if kind_magic == "json-text":
            bucket["json_ok"] += 1

        key_structure[f"{kind}|parts={info['n_parts']}"] += 1
        if kind == "agentHost":
            agenthost_subtypes[info.get("subtype") or "<none>"] += 1

        if kind not in sample_shapes and kind_magic == "json-text":
            shape = json_shape(data)
            if shape is not None:
                sample_shapes[kind] = shape

        found = set(m.decode("ascii") for m in HEX64.findall(data))
        if kind == "agentKv:blob":
            digest = hashlib.sha256(data).hexdigest()
            blob_hashes[info.get("id") or digest] = nbytes
            suffix = info.get("id") or ""
            if len(suffix) == 64:
                bucket["content_address_checked"] += 1
                if digest == suffix:
                    bucket["content_address_match"] += 1
                else:
                    bucket["content_address_mismatch"] += 1
                    blob_sha_mismatch_examples += 1
            # A blob may point at other blobs; ignore a self-hash if present.
            found.discard(suffix)
            if found:
                refs_by_source["agentKv:blob"].update(found)
        else:
            if found:
                refs_by_source[kind].update(found)
            if kind == "checkpointId":
                composer = info.get("composer") or "<none>"
                composers[composer]["checkpoint_rows"] += 1
                composers[composer]["checkpoint_bytes"] += nbytes
                vh = hashlib.sha256(data).hexdigest()
                composers[composer]["checkpoint_hashes"][vh] += 1
                checkpoint_value_hashes[vh] += 1
                composers[composer]["blob_refs"].update(found)
            elif kind == "bubbleId":
                composer = info.get("composer") or "<none>"
                composers[composer]["bubble_rows"] += 1
                composers[composer]["bubble_bytes"] += nbytes
                vh = hashlib.sha256(data).hexdigest()
                composers[composer]["bubble_hashes"][vh] += 1
                bubble_value_hashes[vh] += 1
                composers[composer]["blob_refs"].update(found)

    referenced = set()
    for s in refs_by_source.values():
        referenced.update(s)
    blob_ids = set(blob_hashes)
    referenced_existing = referenced & blob_ids
    unreferenced = blob_ids - referenced
    dangling_refs = referenced - blob_ids

    # unique vs duplicate checkpoint/bubble payloads
    checkpoint_dup_rows = sum(c - 1 for c in checkpoint_value_hashes.values() if c > 1)
    bubble_dup_rows = sum(c - 1 for c in bubble_value_hashes.values() if c > 1)

    composer_rows = []
    for cid, meta in composers.items():
        composer_rows.append({
            "composerId": cid,
            "checkpoint_rows": meta["checkpoint_rows"],
            "checkpoint_bytes": meta["checkpoint_bytes"],
            "checkpoint_gb": gb(meta["checkpoint_bytes"]),
            "unique_checkpoint_payloads": len(meta["checkpoint_hashes"]),
            "bubble_rows": meta["bubble_rows"],
            "bubble_bytes": meta["bubble_bytes"],
            "bubble_gb": gb(meta["bubble_bytes"]),
            "unique_bubble_payloads": len(meta["bubble_hashes"]),
            "referenced_blob_count": len(meta["blob_refs"] & blob_ids),
            "referenced_blob_bytes": sum(blob_hashes[h] for h in (meta["blob_refs"] & blob_ids)),
            "referenced_blob_gb": gb(sum(blob_hashes[h] for h in (meta["blob_refs"] & blob_ids))),
        })
    composer_rows.sort(key=lambda x: x["referenced_blob_bytes"] + x["checkpoint_bytes"] + x["bubble_bytes"], reverse=True)

    cat_out = {}
    for name, bucket in cats.items():
        cat_out[name] = {
            "rows": bucket["rows"],
            "bytes": bucket["bytes"],
            "gb": gb(bucket["bytes"]),
            "magic": dict(bucket["magic"]),
            "size_buckets": dict(bucket["size_buckets"]),
            "json_ok": bucket["json_ok"],
            "content_address_checked": bucket["content_address_checked"],
            "content_address_match": bucket["content_address_match"],
            "content_address_mismatch": bucket["content_address_mismatch"],
        }

    return {
        "label": label,
        "table": table,
        "elapsed_sec": round(time.time() - t0, 1),
        "categories": cat_out,
        "key_structure": dict(key_structure),
        "agenthost_subtypes": dict(agenthost_subtypes),
        "sample_shapes": sample_shapes,
        "blob_count": len(blob_hashes),
        "blob_bytes": sum(blob_hashes.values()),
        "blob_gb": gb(sum(blob_hashes.values())),
        "blob_ids": sorted(blob_ids),  # hashes only, no contents
        "referenced_blob_count": len(referenced_existing),
        "referenced_blob_bytes": sum(blob_hashes[h] for h in referenced_existing),
        "referenced_blob_gb": gb(sum(blob_hashes[h] for h in referenced_existing)),
        "referenced_blob_ids": sorted(referenced_existing),
        "unreferenced_blob_count": len(unreferenced),
        "unreferenced_blob_bytes": sum(blob_hashes[h] for h in unreferenced),
        "unreferenced_blob_gb": gb(sum(blob_hashes[h] for h in unreferenced)),
        "dangling_ref_count": len(dangling_refs),
        "blob_sizes": blob_hashes,
        "refs_by_source_counts": {k: len(v) for k, v in refs_by_source.items()},
        "checkpoint_unique_payloads": len(checkpoint_value_hashes),
        "checkpoint_duplicate_extra_rows": checkpoint_dup_rows,
        "bubble_unique_payloads": len(bubble_value_hashes),
        "bubble_duplicate_extra_rows": bubble_dup_rows,
        "composers": composer_rows[:40],
        "composer_count_with_kv": len(composer_rows),
    }


def db_meta(con) -> dict:
    page_size = con.execute("PRAGMA page_size").fetchone()[0]
    page_count = con.execute("PRAGMA page_count").fetchone()[0]
    freelist = con.execute("PRAGMA freelist_count").fetchone()[0]
    journal = con.execute("PRAGMA journal_mode").fetchone()[0]
    schema = [
        {"type": r[0], "name": r[1], "tbl_name": r[2], "sql": r[3]}
        for r in con.execute(
            "SELECT type, name, tbl_name, sql FROM sqlite_master ORDER BY type, name"
        )
    ]
    tables = {}
    for row in schema:
        if row["type"] != "table":
            continue
        name = row["name"]
        try:
            count = con.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
        except Exception:
            count = None
        tables[name] = {"rows": count, "sql": row["sql"]}
    return {
        "page_size": page_size,
        "page_count": page_count,
        "freelist_count": freelist,
        "freelist_gb": gb(page_size * freelist),
        "journal_mode": journal,
        "tables": tables,
        "schema": schema,
    }


def scan_table_refs(con, table: str, key_col: str = "key", value_col: str = "value") -> dict:
    refs_by_source = defaultdict(set)
    rows = 0
    try:
        sql = f'SELECT "{key_col}", "{value_col}" FROM "{table}"'
        cursor = con.execute(sql)
    except Exception as exc:
        return {"error": str(exc), "refs_by_source_counts": {}, "ref_ids": []}
    for key, value in cursor:
        rows += 1
        key = key or ""
        data = as_bytes(value)
        found = set(m.decode("ascii") for m in HEX64.findall(data))
        if not found:
            continue
        info = key_parts(key)
        refs_by_source[info["kind"]].update(found)
    all_refs = set()
    for s in refs_by_source.values():
        all_refs.update(s)
    return {
        "rows_scanned": rows,
        "refs_by_source_counts": {k: len(v) for k, v in refs_by_source.items()},
        "ref_ids": sorted(all_refs),
        "ref_count": len(all_refs),
    }


def analyze_itemtable_agenthost(con) -> dict:
    subtypes = Counter()
    magic = Counter()
    rows = 0
    total = 0
    shapes = {}
    checkpoint_hashes = Counter()
    refs = set()
    refs_by_subtype = defaultdict(set)
    for key, value in con.execute("SELECT key, value FROM ItemTable"):
        key = key or ""
        data = as_bytes(value)
        rows += 1
        total += len(data)
        info = key_parts(key)
        subtype = info.get("subtype") or info["kind"]
        subtypes[subtype] += 1
        magic[magic_kind(data)] += 1
        found = set(m.decode("ascii") for m in HEX64.findall(data))
        if found:
            refs.update(found)
            refs_by_subtype[subtype].update(found)
        if subtype not in shapes and magic_kind(data) == "json-text":
            shape = json_shape(data)
            if shape is not None:
                shapes[subtype] = shape
        if subtype == "checkpoints":
            checkpoint_hashes[hashlib.sha256(data).hexdigest()] += 1
    return {
        "rows": rows,
        "bytes": total,
        "gb": gb(total),
        "subtypes": dict(subtypes),
        "magic": dict(magic),
        "sample_shapes": shapes,
        "checkpoint_unique_payloads": len(checkpoint_hashes),
        "checkpoint_duplicate_extra_rows": sum(c - 1 for c in checkpoint_hashes.values() if c > 1),
        "hex64_ref_count": len(refs),
        "hex64_refs_by_subtype": {k: len(v) for k, v in refs_by_subtype.items()},
        "hex64_ref_ids": sorted(refs),
    }


def analyze_grok_session(session_dir: Path) -> dict:
    db = session_dir / "session.sqlite"
    meta_path = session_dir / "meta.json"
    meta_keys = []
    if meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            if isinstance(meta, dict):
                meta_keys = sorted(meta.keys())
        except Exception:
            meta_keys = ["<unreadable>"]
    st = db.stat()
    con = connect_ro(db)
    try:
        meta = db_meta(con)
        kv = analyze_kv(con, "cursorDiskKV", session_dir.name)
        item = analyze_itemtable_agenthost(con)
    finally:
        con.close()
    blob_ids = set(kv.get("blob_ids") or [])
    blob_sizes = kv.get("blob_sizes") or {}
    kv_refs = set(kv.get("referenced_blob_ids") or [])
    item_refs = set(item.get("hex64_ref_ids") or [])
    combined_refs = (kv_refs | item_refs) & blob_ids
    unreferenced = blob_ids - combined_refs
    item_hit = item_refs & blob_ids
    item_dangling = item_refs - blob_ids
    item.pop("hex64_ref_ids", None)
    kv_out = {k: v for k, v in kv.items() if k not in ("blob_ids", "referenced_blob_ids", "blob_sizes")}
    kv_out["combined_referenced_blob_count"] = len(combined_refs)
    kv_out["combined_referenced_blob_gb"] = gb(sum(blob_sizes.get(h, 0) for h in combined_refs))
    kv_out["combined_unreferenced_blob_count"] = len(unreferenced)
    kv_out["combined_unreferenced_blob_gb"] = gb(sum(blob_sizes.get(h, 0) for h in unreferenced))
    return {
        "session_id": session_dir.name,
        "db_bytes": st.st_size,
        "db_gb": gb(st.st_size),
        "mtime": datetime.fromtimestamp(st.st_mtime).isoformat(sep=" ", timespec="seconds"),
        "ctime": datetime.fromtimestamp(st.st_ctime).isoformat(sep=" ", timespec="seconds"),
        "page_size": meta["page_size"],
        "page_count": meta["page_count"],
        "freelist_count": meta["freelist_count"],
        "freelist_gb": meta["freelist_gb"],
        "journal_mode": meta["journal_mode"],
        "tables": {k: {"rows": v["rows"]} for k, v in meta["tables"].items()},
        "meta_keys": meta_keys,
        "itemtable": item,
        "kv": kv_out,
        "itemtable_blob_refs_matched": len(item_hit),
        "itemtable_dangling_hex64": len(item_dangling),
        "blob_ids": kv["blob_ids"],
        "blob_id_count": len(blob_ids),
        "blob_sizes": blob_sizes,
    }


def cross_session_overlap(sessions: list[dict], cursor_blob_ids: set[str]) -> dict:
    hash_sessions = defaultdict(set)
    hash_size = {}
    for s in sessions:
        # blob sizes are not in blob_ids list; recover from kv if present
        pass
    # We stored only ids. Recompute overlap by ids only; sizes estimated later if needed.
    for s in sessions:
        for h in s.get("blob_ids") or []:
            hash_sessions[h].add(s["session_id"])
    multi = {h: sorted(v) for h, v in hash_sessions.items() if len(v) > 1}
    cursor_overlap = sorted(set(hash_sessions) & cursor_blob_ids)
    session_overlap_counts = []
    ids = [s["session_id"] for s in sessions]
    for i, a in enumerate(ids):
        set_a = set(sessions[i].get("blob_ids") or [])
        for j in range(i + 1, len(ids)):
            set_b = set(sessions[j].get("blob_ids") or [])
            inter = set_a & set_b
            if inter:
                session_overlap_counts.append({
                    "a": a,
                    "b": ids[j],
                    "shared_blob_ids": len(inter),
                    "a_blobs": len(set_a),
                    "b_blobs": len(set_b),
                })
    session_overlap_counts.sort(key=lambda x: x["shared_blob_ids"], reverse=True)
    return {
        "unique_blob_ids_across_grok": len(hash_sessions),
        "blob_ids_in_multiple_sessions": len(multi),
        "cursor_and_grok_shared_blob_ids": len(cursor_overlap),
        "top_session_overlaps": session_overlap_counts[:20],
        "multi_session_examples": [
            {"blob_id": h, "sessions": sess[:8], "session_count": len(sess)}
            for h, sess in list(multi.items())[:10]
        ],
    }


def main() -> int:
    out_json = Path(sys.argv[1])
    started = datetime.now().isoformat(sep=" ", timespec="seconds")
    print("Opening Cursor state.vscdb read-only...")
    con = connect_ro(CURSOR_STATE)
    try:
        print("Reading Cursor schema and pragmas...")
        cursor_meta = db_meta(con)
        headers = inspect_cursor_headers(con)
        header_refs = scan_table_refs(con, "composerHeaders", "composerId", "value")
        print("Analyzing Cursor cursorDiskKV...")
        cursor_kv = analyze_kv(con, "cursorDiskKV", "cursor-state")
        print("Analyzing Cursor ItemTable agentHost-like keys...")
        cursor_item = analyze_itemtable_agenthost(con)
    finally:
        con.close()

    cursor_blob_ids_early = set(cursor_kv.get("blob_ids") or [])
    extra_refs = set(header_refs.get("ref_ids") or []) | set(cursor_item.get("hex64_ref_ids") or [])
    extra_hit = extra_refs & cursor_blob_ids_early
    extra_dangling = extra_refs - cursor_blob_ids_early
    header_refs.pop("ref_ids", None)
    cursor_item.pop("hex64_ref_ids", None)

    sessions = []
    if GROK_SESSIONS.exists():
        dirs = [p for p in GROK_SESSIONS.iterdir() if (p / "session.sqlite").exists()]
        dirs.sort(key=lambda p: (p / "session.sqlite").stat().st_size, reverse=True)
        for i, d in enumerate(dirs, 1):
            print(f"Analyzing Grok session {i}/{len(dirs)} {d.name}...")
            sessions.append(analyze_grok_session(d))

    cursor_blob_ids = set(cursor_kv.get("blob_ids") or [])
    cursor_sizes = cursor_kv.get("blob_sizes") or {}
    cursor_kv_refs = set(cursor_kv.get("referenced_blob_ids") or [])
    combined_cursor_refs = (cursor_kv_refs | extra_hit) & cursor_blob_ids
    combined_cursor_unref = cursor_blob_ids - combined_cursor_refs
    overlap = cross_session_overlap(sessions, cursor_blob_ids)

    grok_total_bytes = 0
    grok_unique_payload_bytes = 0
    seen_grok = {}
    for s in sessions:
        grok_total_bytes += s.get("db_bytes") or 0
        for h, sz in (s.get("blob_sizes") or {}).items():
            if h not in seen_grok:
                seen_grok[h] = sz
                grok_unique_payload_bytes += sz

    # Drop full blob id lists and size maps from persisted session payloads.
    sessions_out = []
    for s in sessions:
        item = dict(s)
        item["blob_id_count"] = len(item.pop("blob_ids", []) or [])
        item.pop("blob_sizes", None)
        sessions_out.append(item)

    cursor_kv_out = dict(cursor_kv)
    cursor_kv_out.pop("blob_ids", None)
    cursor_kv_out.pop("referenced_blob_ids", None)
    cursor_kv_out.pop("blob_sizes", None)
    cursor_kv_out["combined_referenced_blob_count"] = len(combined_cursor_refs)
    cursor_kv_out["combined_referenced_blob_gb"] = gb(sum(cursor_sizes.get(h, 0) for h in combined_cursor_refs))
    cursor_kv_out["combined_unreferenced_blob_count"] = len(combined_cursor_unref)
    cursor_kv_out["combined_unreferenced_blob_gb"] = gb(sum(cursor_sizes.get(h, 0) for h in combined_cursor_unref))
    cursor_kv_out["extra_table_blob_refs_matched"] = len(extra_hit)
    cursor_kv_out["extra_table_dangling_hex64"] = len(extra_dangling)

    header_dates = [h.get("createdAt") for h in headers.get("headers") or [] if h.get("createdAt")]
    header_updated = [h.get("lastUpdatedAt") for h in headers.get("headers") or [] if h.get("lastUpdatedAt")]

    payload = {
        "started": started,
        "finished": datetime.now().isoformat(sep=" ", timespec="seconds"),
        "cursor": {
            "db": str(CURSOR_STATE),
            "db_bytes": CURSOR_STATE.stat().st_size,
            "db_gb": gb(CURSOR_STATE.stat().st_size),
            "meta": {
                "page_size": cursor_meta["page_size"],
                "page_count": cursor_meta["page_count"],
                "freelist_count": cursor_meta["freelist_count"],
                "freelist_gb": cursor_meta["freelist_gb"],
                "journal_mode": cursor_meta["journal_mode"],
                "tables": {k: {"rows": v["rows"], "sql": v["sql"]} for k, v in cursor_meta["tables"].items()},
            },
            "headers": headers,
            "header_created_min": min(header_dates) if header_dates else None,
            "header_created_max": max(header_dates) if header_dates else None,
            "header_updated_min": min(header_updated) if header_updated else None,
            "header_updated_max": max(header_updated) if header_updated else None,
            "header_refs": header_refs,
            "itemtable": cursor_item,
            "kv": cursor_kv_out,
        },
        "grok": {
            "session_count": len(sessions_out),
            "total_db_gb": gb(grok_total_bytes),
            "unique_blob_payload_gb": gb(grok_unique_payload_bytes),
            "sessions": sessions_out,
            "overlap": overlap,
        },
    }
    out_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"WROTE {out_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

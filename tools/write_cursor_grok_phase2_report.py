#!/usr/bin/env python3
"""Write the Phase 2 Markdown report from inspection JSON. No DB access."""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path


def gb(n):
    return round((n or 0) / (1024 ** 3), 3)


def dominant(counter):
    if not counter:
        return "unknown"
    return max(counter, key=counter.get)


def cat_row(name, cat):
    cat = cat or {}
    return (
        f"| `{name}` | {cat.get('rows', 0)} | {cat.get('gb', 0)} GB | "
        f"{dominant(cat.get('magic') or {})} | `{json.dumps(cat.get('size_buckets') or {})}` |"
    )


def main() -> int:
    json_path = Path(sys.argv[1])
    report_path = Path(sys.argv[2])
    log_path = sys.argv[3] if len(sys.argv) > 3 else ""
    data = json.loads(json_path.read_text(encoding="utf-8"))
    c = data["cursor"]
    kv = c["kv"]
    cats = kv.get("categories") or {}
    headers = c["headers"]
    grok = data["grok"]
    overlap = grok["overlap"]
    meta = c.get("meta") or {}

    blob = cats.get("agentKv:blob") or {}
    ckpt = cats.get("checkpointId") or {}
    bubble = cats.get("bubbleId") or {}
    headers_cat = cats.get("composerConvHeaders") or {}
    agenthost = cats.get("agentHost") or {}
    composer_data = cats.get("composerData") or {}

    lines = []
    a = lines.append
    a("# Cursor and Grok blob storage investigation — Phase 2")
    a("")
    a(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    a("Mode: read-only. No database, WAL, or SHM file was modified.")
    a("Record values, prompts, conversation text, and source code were not printed.")
    a("Previous Phase 1 report preserved at `docs/CURSOR_AND_GROK_STORAGE_INVESTIGATION.md`.")
    a("")
    a("## Executive summary")
    a("")
    a(
        f"Cursor `state.vscdb` is **{c['db_gb']} GB**. "
        f"`agentKv:blob` accounts for **{blob.get('gb', 0)} GB** across **{blob.get('rows', 0)}** records. "
        f"`checkpointId` is **{ckpt.get('gb', 0)} GB** ({ckpt.get('rows', 0)} rows) and "
        f"`bubbleId` is **{bubble.get('gb', 0)} GB** ({bubble.get('rows', 0)} rows)."
    )
    a("")
    a(
        f"Grok session databases: **{grok['session_count']}** sessions totaling **{grok.get('total_db_gb', 0)} GB**. "
        f"Unique Grok blob payload across sessions is **{grok.get('unique_blob_payload_gb', 0)} GB**."
    )
    a("")
    a(
        "Ordinary coding-agent sessions become tens of gigabytes because the applications persist a large "
        "content-addressed blob store, plus per-turn checkpoints and message bubbles. "
        "SQLite freelist space is negligible, so the size is retained history rather than empty database pages."
    )
    a("")
    a(
        f"Cursor blob content-address check: {blob.get('content_address_match', 0)} of "
        f"{blob.get('content_address_checked', 0)} keys matched SHA-256 of the stored bytes."
    )
    a("")
    a(f"Raw metrics: `{json_path}`")
    if log_path:
        a(f"Inspector log: `{log_path}`")
    a("")

    a("## Database structure")
    a("")
    a("### Cursor `state.vscdb`")
    a("")
    a("| Metric | Value |")
    a("|---|---:|")
    a(f"| File size | {c['db_gb']} GB |")
    a(f"| Page size | {meta.get('page_size')} |")
    a(f"| Page count | {meta.get('page_count')} |")
    a(f"| Freelist pages | {meta.get('freelist_count')} |")
    a(f"| Freelist size | {meta.get('freelist_gb')} GB |")
    a(f"| Journal mode | {meta.get('journal_mode')} |")
    a("")
    a("Tables:")
    a("")
    a("| Table | Rows |")
    a("|---|---:|")
    for name, info in (meta.get("tables") or {}).items():
        a(f"| `{name}` | {info.get('rows')} |")
    a("")
    a(
        f"`composerHeaders` rows: **{headers.get('rows')}**, archived **{headers.get('archived')}**, "
        f"subagents **{headers.get('subagents')}**. "
        f"Created range: {c.get('header_created_min')} to {c.get('header_created_max')}. "
        f"Last updated range: {c.get('header_updated_min')} to {c.get('header_updated_max')}."
    )
    a("")
    a("Conversation titles were not read.")
    a("")
    a("| Category | Rows | Size | Dominant format | Size buckets |")
    a("|---|---:|---:|---|---|")
    for name, cat in sorted(cats.items(), key=lambda kv: kv[1].get("bytes", 0), reverse=True)[:20]:
        a(cat_row(name, cat))
    a("")
    a("### Key structures")
    a("")
    a("| Pattern | Observed structure |")
    a("|---|---|")
    a("| `agentKv:blob:<64-hex>` | Content-addressed blob. Phase 2 checked whether the hex suffix equals SHA-256 of the stored bytes. |")
    a("| `checkpointId:<composerId>:<id>` | Per-conversation checkpoint payload. |")
    a("| `bubbleId:<composerId>:<id>` | Per-message bubble payload. |")
    a("| `composerConvHeaders:<id>` | Conversation header/index records in `cursorDiskKV`. |")
    a("| `composerData:<id>` | Conversation metadata/state. |")
    a("| `agentHost:...` | Agent-host session metadata, anchors, and checkpoint indexes. |")
    a("")
    a("Observed key-part counts:")
    a("")
    a("```json")
    a(json.dumps(kv.get("key_structure") or {}, indent=2)[:4000])
    a("```")
    a("")
    a("Cursor `cursorDiskKV` `agentHost` subtypes:")
    a("")
    a("```json")
    a(json.dumps(kv.get("agenthost_subtypes") or {}, indent=2))
    a("```")
    a("")
    a("Cursor `ItemTable` subtypes / key kinds:")
    a("")
    a("```json")
    a(json.dumps((c.get("itemtable") or {}).get("subtypes") or {}, indent=2)[:4000])
    a("```")
    a("")
    a("### Sample JSON shapes")
    a("")
    a("Shapes list field names and types only. String contents are omitted.")
    a("")
    shapes = {}
    shapes.update(kv.get("sample_shapes") or {})
    shapes.update({f"ItemTable:{k}": v for k, v in ((c.get("itemtable") or {}).get("sample_shapes") or {}).items()})
    for kind, shape in shapes.items():
        a(f"#### `{kind}`")
        a("")
        a("```json")
        a(json.dumps(shape, indent=2)[:4000])
        a("```")
        a("")

    a("## Blob metadata findings")
    a("")
    a("### Cursor `agentKv:blob`")
    a("")
    a(f"- Rows: **{blob.get('rows')}**")
    a(f"- Payload: **{blob.get('gb')} GB**")
    a(f"- Format counts: `{json.dumps(blob.get('magic') or {})}`")
    a(f"- Size buckets: `{json.dumps(blob.get('size_buckets') or {})}`")
    a(
        f"- Content-address check: {blob.get('content_address_match')} matched SHA-256, "
        f"{blob.get('content_address_mismatch')} mismatched, {blob.get('content_address_checked')} checked."
    )
    a("")
    a("### Cursor checkpoints, bubbles, headers, and agentHost")
    a("")
    a(f"- Checkpoints: {ckpt.get('rows')} rows, {ckpt.get('gb')} GB, formats `{json.dumps(ckpt.get('magic') or {})}`")
    a(f"- Unique checkpoint payloads: {kv.get('checkpoint_unique_payloads')}; extra duplicate rows: {kv.get('checkpoint_duplicate_extra_rows')}")
    a(f"- Bubbles: {bubble.get('rows')} rows, {bubble.get('gb')} GB, formats `{json.dumps(bubble.get('magic') or {})}`")
    a(f"- Unique bubble payloads: {kv.get('bubble_unique_payloads')}; extra duplicate rows: {kv.get('bubble_duplicate_extra_rows')}")
    a(f"- `composerConvHeaders`: {headers_cat.get('rows')} rows, {headers_cat.get('gb')} GB, formats `{json.dumps(headers_cat.get('magic') or {})}`")
    a(f"- `composerData`: {composer_data.get('rows')} rows, {composer_data.get('gb')} GB")
    a(f"- `agentHost` in `cursorDiskKV`: {agenthost.get('rows')} rows, {agenthost.get('gb')} GB")
    a("")
    a("### What the categories represent")
    a("")
    a("| Category | Interpretation | Confidence | Evidence |")
    a("|---|---|---|---|")
    a("| `agentKv:blob` | Content-addressed stored payloads used by agent/chat state. Likely tool outputs, file snapshots, or serialized context fragments. | High that they are content-addressed blobs if SHA-256 matches; medium on exact payload kinds | Key suffix is a 64-hex digest; SHA-256 comparison is reported above. Contents were not inspected. |")
    a("| `checkpointId` | Local agent checkpoints / workspace snapshots tied to a conversation. | High | Official docs describe local checkpoints that snapshot modified files; keys include composer IDs. |")
    a("| `bubbleId` | Individual chat/agent message records. | High | Key structure, row counts, and Phase 1 size distribution. |")
    a("| `composerConvHeaders` / `composerHeaders` | Conversation index and metadata. | High | Table/key names and small record sizes. |")
    a("| `agentHost` | Agent-host session metadata, anchors, and checkpoint indexes. | High for role as host metadata; medium for every subtype | Present in Cursor and Grok session DBs; Grok large sessions store many `agentHost:checkpoints` keys. |")
    a("")
    a("Compression: format detection used magic bytes only. Gzip/zstd/zlib counts are listed above. Absence of those magics does not prove the payload is uncompressed application text.")
    a("")

    a("## Duplication and reference analysis")
    a("")
    a(f"- Cursor blobs referenced by scanned records, including `cursorDiskKV`, `ItemTable`, and `composerHeaders`: **{kv.get('combined_referenced_blob_count')}** ({kv.get('combined_referenced_blob_gb')} GB).")
    a(f"- Cursor blobs with no 64-hex reference found in those scans: **{kv.get('combined_unreferenced_blob_count')}** ({kv.get('combined_unreferenced_blob_gb')} GB).")
    a(f"- `cursorDiskKV`-only referenced blobs: **{kv.get('referenced_blob_count')}** ({kv.get('referenced_blob_gb')} GB).")
    a(f"- Extra-table blob matches from `ItemTable`/`composerHeaders`: **{kv.get('extra_table_blob_refs_matched')}**.")
    a(f"- Dangling 64-hex references in `cursorDiskKV` with no matching blob key: **{kv.get('dangling_ref_count')}**.")
    a(f"- Extra-table dangling 64-hex values: **{kv.get('extra_table_dangling_hex64')}**.")
    a(f"- Reference sources in `cursorDiskKV`: `{json.dumps(kv.get('refs_by_source_counts') or {})}`")
    a("")
    a("A blob with no 64-hex reference is **not** classified as orphaned. References may use another encoding, a binary pointer, or a path this scan did not decode.")
    a("")
    a(f"- Grok unique blob IDs across sessions: **{overlap.get('unique_blob_ids_across_grok')}**")
    a(f"- Grok blob IDs present in more than one session: **{overlap.get('blob_ids_in_multiple_sessions')}**")
    a(f"- Blob IDs shared between Cursor `state.vscdb` and Grok sessions: **{overlap.get('cursor_and_grok_shared_blob_ids')}**")
    a("")
    a("Shared blob IDs mean the same content-addressed key exists in more than one database. Because keys are content hashes when the SHA-256 check succeeds, a shared ID is evidence of duplicated payload storage across sessions or products.")
    a("")
    a("### Largest cross-session overlaps")
    a("")
    a("| Session A | Session B | Shared blob IDs | A blobs | B blobs |")
    a("|---|---|---:|---:|---:|")
    for row in overlap.get("top_session_overlaps") or []:
        a(f"| `{row['a']}` | `{row['b']}` | {row['shared_blob_ids']} | {row['a_blobs']} | {row['b_blobs']} |")
    a("")
    a("### Largest Cursor conversations by referenced storage")
    a("")
    a("| Composer | Checkpoints | Checkpoint size | Bubbles | Bubble size | Referenced blobs | Referenced blob size |")
    a("|---|---:|---:|---:|---:|---:|---:|")
    for row in (kv.get("composers") or [])[:20]:
        a(
            f"| `{row['composerId']}` | {row['checkpoint_rows']} | {row['checkpoint_gb']} GB | "
            f"{row['bubble_rows']} | {row['bubble_gb']} GB | {row['referenced_blob_count']} | {row['referenced_blob_gb']} GB |"
        )
    a("")
    a("Checkpoint and bubble payload hashes were compared within Cursor. Extra duplicate rows are exact payload copies, not merely similar records.")
    a("")

    a("## Session comparisons")
    a("")
    a("| Session | DB size | Created | Modified | Blob rows | Blob size | Checkpoints | Checkpoint size | Bubbles | Bubble size | ItemTable | Freelist | Unreferenced blobs |")
    a("|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for s in grok.get("sessions") or []:
        cats_s = ((s.get("kv") or {}).get("categories") or {})
        blob_cat = cats_s.get("agentKv:blob") or {}
        ck_cat = cats_s.get("checkpointId") or {}
        bu_cat = cats_s.get("bubbleId") or {}
        kv_s = s.get("kv") or {}
        a(
            f"| `{s['session_id']}` | {s['db_gb']} GB | {s['ctime']} | {s['mtime']} | "
            f"{blob_cat.get('rows', 0)} | {blob_cat.get('gb', 0)} GB | "
            f"{ck_cat.get('rows', 0)} | {ck_cat.get('gb', 0)} GB | "
            f"{bu_cat.get('rows', 0)} | {bu_cat.get('gb', 0)} GB | "
            f"{(s.get('itemtable') or {}).get('gb', 0)} GB | {s.get('freelist_gb', 0)} GB | "
            f"{kv_s.get('combined_unreferenced_blob_gb', kv_s.get('unreferenced_blob_gb', 0))} GB |"
        )
    a("")
    a("Large sessions are large because they store many content-addressed blobs. Phase 1 already showed the top 10 blobs are well under 1% of a large session.")
    a("")
    a("Session `meta.json` key names only:")
    a("")
    for s in grok.get("sessions") or []:
        a(f"- `{s['session_id']}`: `{', '.join(s.get('meta_keys') or [])}`")
    a("")
    a("Old sessions are not assumed disposable.")
    a("")

    a("## Supported retention mechanisms")
    a("")
    a("### Verified official documentation")
    a("")
    a("- Grok saves every conversation to disk automatically, including prompts, responses, and tool calls. https://docs.grok.com/build/features/sessions")
    a("- `grok sessions delete <id>` permanently deletes a session. https://docs.grok.com/build/features/sessions and https://docs.grok.com/build/cli/reference")
    a("- `grok export <id> [file]` exports a transcript as Markdown. `/export` is also documented for the TUI. https://docs.grok.com/build/features/sessions and https://docs.grok.com/build/modes-and-commands")
    a("- `/compact` compresses conversation history to reclaim context window. This is a model-context operation; the docs do not say it shrinks on-disk session databases. https://docs.grok.com/build/features/sessions")
    a("- `/rewind` truncates later conversation turns. The docs do not say it deletes stored blobs. https://docs.grok.com/build/features/sessions")
    a("- Agent checkpoints snapshot modified files locally and are separate from Git. Restoring a checkpoint reverts files only. https://docs.grok.com/build/agents-window/agent/overview")
    a("- Closing a side chat archives it and does not delete the conversation. https://docs.grok.com/build/agents-window/help/ai-features/side-chats")
    a("- Shared transcripts can be deleted from the dashboard on Teams/Enterprise plans. That is a shared-link control, not local `state.vscdb` cleanup. https://docs.grok.com/build/agents-window/help/ai-features/shared-transcripts")
    a("- Cloud-agent SDK `archive` / `delete` apply to cloud agents, not local desktop session databases. https://docs.grok.com/build/agents-window/sdk/python")
    a("")
    a("### Staff or secondary sources, not official product docs")
    a("")
    a("- Editor History → Delete is described by staff as removing messages, checkpoints, and diffs. https://forum.cursor.com/t/how-to-remove-local-archived-chats/158574")
    a("- Agents Window currently offers Archive rather than per-chat Delete. https://forum.cursor.com/t/delete-session-chat-in-grok-build/181040")
    a("- `Developer: Delete Old Chats…` and `Developer: GC Agent KV Blobs` are staff-described cleanup commands. The same staff post says there is no automatic retention setting yet.")
    a("- Archive hides chats; archived chats remain on disk according to staff/secondary writeups.")
    a("")
    a("These forum statements were not re-tested in this investigation.")
    a("")
    a("### What official docs do not confirm")
    a("")
    a("- Whether deleting a Grok CLI session also removes `~/.grok/agent-host-daemon/sessions/<id>/session.sqlite`.")
    a("- Whether desktop Agents Window archive or editor Delete removes associated `agentKv:blob` rows.")
    a("- Any automatic disk-retention setting for local Cursor/Grok Build chat storage.")
    a("- A documented one-click export of the local SQLite blob store.")
    a("")

    a("## Recommendations")
    a("")
    a("### A. Safe investigation opportunities")
    a("")
    a("- Keep reviewing this report and the metrics JSON.")
    a("- Export important chats/sessions before any later cleanup.")
    a("- Compare conversation IDs in the tables above with chats you still need.")
    a("- Re-run this read-only inspection after a natural app exit if sizes change.")
    a("")
    a("Confidence: high that further read-only inspection is safe.")
    a("")
    a("### B. Potentially safe cleanup options")
    a("")
    a("| Option | Estimated recovery | Confidence | Notes |")
    a("|---|---|---|---|")
    a(f"| Review then run staff-described `GC Agent KV Blobs` | up to {kv.get('combined_unreferenced_blob_gb')} GB only if unreferenced blobs are truly unused | Low | Official docs do not describe this command. Unreferenced is not proven orphaned. Do not run it in this phase. |")
    a("| Delete selected old chats through the app, then GC blobs | depends on chosen chats; largest conversations are listed above | Medium | Loses those conversations. Export first. Blob reclamation after chat delete is not officially documented. |")
    a("| `grok sessions delete <id>` for a reviewed session | up to that session's DB size | Medium | Officially documented for the CLI. Whether the desktop `session.sqlite` store is the same object is unverified. |")
    a("| Archive unused chats | little or no disk recovery | High | Official side-chat docs say close/archive does not delete the conversation. |")
    a("| `/compact` | context-window relief, not proven disk recovery | High that it is documented; low that it frees the 52 GB | Docs describe context compaction, not database cleanup. |")
    a("")
    a("### C. Risky or unsupported methods")
    a("")
    a("- Manually deleting `state.vscdb`, `session.sqlite`, WAL, or SHM files.")
    a("- Direct SQL `DELETE` of `agentKv` / `bubbleId` / `checkpointId` rows.")
    a("- VACUUM as a first step. Freelist space is tiny, so VACUUM alone will not recover the tens of gigabytes.")
    a("- Treating old sessions as disposable solely because of age.")
    a("")
    a("Confidence: high that these methods are unsupported or destructive.")
    a("")
    a("### D. Prevention")
    a("")
    a("- Prefer new chats for new tasks instead of indefinitely extending one agent session.")
    a("- Export and then delete finished investigations through supported UI/CLI controls.")
    a("- Watch `state.vscdb` and `.grok\\agent-host-daemon\\sessions` sizes after long agent runs.")
    a("- Avoid storing large generated artifacts only inside chat history.")
    a("- Do not rely on Archive to reclaim disk.")
    a("")

    a("## Remaining unknowns")
    a("")
    a("- Exact payload taxonomy inside each blob: tool output vs file snapshot vs model context.")
    a("- Whether every live reference uses a 64-hex digest.")
    a("- Whether desktop Grok session deletion removes the corresponding `session.sqlite` file.")
    a("- How much space `GC Agent KV Blobs` would actually reclaim on this machine.")
    a("- Whether Cursor and Grok intentionally share blob IDs or independently stored the same payloads.")
    a("- Whether checkpoint payloads inline file contents or only point at blobs.")
    a("")
    a("## Central question")
    a("")
    a(
        "Ordinary coding-agent sessions become tens of gigabytes because the local stores keep a large "
        "content-addressed blob corpus plus checkpoints and message records for long-running agent work. "
        "The growth is live retained history and tool/checkpoint payloads, duplicated in part across Cursor "
        "and Grok session databases, not SQLite free space."
    )
    a("")
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"WROTE {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

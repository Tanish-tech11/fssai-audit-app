"""FASSI Publisher: remote MCP connector for Claude Cowork.

Lets Claude Cowork publish changed rule/regulation files into the FASSI audit web app
(versioned in Supabase, so employees see the new engine version on their next page load).

Deploy as a Render web service from this repository:
    Build command:  pip install -r requirements.txt
    Start command:  python mcp_server.py

Environment:
    SUPABASE_URL, SUPABASE_SERVICE_KEY   same Supabase project as the Streamlit app
    MCP_TOKEN                            long random secret; the Claude connector sends
                                         "Authorization: Bearer <MCP_TOKEN>"
    ANTHROPIC_API_KEY                    needed only for drafting instrument proposals
    ANTHROPIC_MODEL                      optional, default claude-opus-5-5
    SKILL_DIR                            optional, default ./skills/fssai-label-audit

The connector URL is https://<service>.onrender.com/mcp (health check: /health).
"""
import datetime
import hmac
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path

import uvicorn
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from mcp.server.mcpserver import MCPServer

import updates

BASE = Path(__file__).parent
SKILL_DIR = Path(os.getenv("SKILL_DIR", BASE / "skills" / "fssai-label-audit"))
MODEL = os.getenv("ANTHROPIC_MODEL", "claude-opus-5-5")
ACTOR = os.getenv("MCP_ACTOR", "Claude Cowork")
TOKEN = (os.getenv("MCP_TOKEN") or "").strip()

MAX_TEXT = 2_000_000
MAX_PDF_BYTES = 40 * 1024 * 1024

mcp = MCPServer(
    name="FASSI Publisher",
    instructions=(
        "Tools to publish changes from this Claude Cowork project into the FASSI Label Audit web app "
        "used by the client's employees. When the user asks to change a rule or regulation: (1) produce "
        "the complete updated engine file text, and (2) when the user says to update/publish to the app, "
        "call publish_skill_file for that file, or publish_reference_data for the reference data sheet. "
        "For a new regulation PDF given by URL, use add_instrument_from_url then draft_update/apply_update. "
        "For ledger changes use update_ledger_cell or add_ledger_row. Always pass a short note describing "
        "the change. Publishing creates a new version and writes the change log; employees get the new "
        "version on their next page load. Ask before overwriting content if the user did not say to publish."
    ),
)


# ------------------------------------------------------------------ helpers
def _sb():
    url, key = os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_SERVICE_KEY")
    if not (url and key):
        raise RuntimeError("SUPABASE_URL and SUPABASE_SERVICE_KEY must be set on this service.")
    from supabase import create_client
    return create_client(url, key)


def _api_key():
    key = (os.getenv("ANTHROPIC_API_KEY") or "").strip().strip("\"'")
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY is not set on this service.")
    return key


def _order(name):
    m = re.match(r"(\d+)([A-Za-z]?)", Path(name).name)
    return (int(m.group(1)), m.group(2)) if m else (999, name)


def _clean_name(file_name, allow_xlsx=True):
    name = (file_name or "").strip()
    if (
        not re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z_.-]{0,90}\.(md|xlsx)", name)
        or ".." in name
    ):
        raise ValueError(
            "file_name must be a plain .md engine file name (for example 02_schedules.md) "
            "or 06_reference_data.xlsx, with no folders."
        )
    if name.endswith(".xlsx") and (not allow_xlsx or name != updates.REFERENCE_NAME):
        raise ValueError("The only .xlsx file allowed is 06_reference_data.xlsx (published as sheet text).")
    return name


def _reference_text_from_disk():
    xl = SKILL_DIR / updates.REFERENCE_NAME
    if not xl.exists():
        return ""
    skip = [x.strip().lower() for x in os.getenv("SKIP_SHEETS", "schedule").split(",") if x.strip()]
    import openpyxl
    wb = openpyxl.load_workbook(xl, read_only=True, data_only=True)
    out = []
    for ws in wb.worksheets:
        if any(s in ws.title.lower() for s in skip):
            continue
        out.append(f"## Sheet: {ws.title}")
        for row in ws.iter_rows(values_only=True):
            if any(c is not None for c in row):
                out.append(" | ".join("" if c is None else str(c) for c in row))
    return "\n".join(out)


def _current_version(sb, name):
    try:
        r = (
            sb.table("skill_versions")
            .select("version,created_at,created_by,note")
            .eq("file_name", name)
            .eq("is_current", True)
            .order("id", desc=True)
            .limit(1)
            .execute()
            .data
        )
        return r[0] if r else None
    except Exception:
        return None


def _engine_texts(sb):
    texts = updates.current_texts(sb, str(SKILL_DIR))
    if updates.REFERENCE_NAME not in texts:
        disk = _reference_text_from_disk()
        if disk:
            texts[updates.REFERENCE_NAME] = disk
    return texts


def _publish(name, content, note):
    sb = _sb()
    name = _clean_name(name)
    if not isinstance(content, str) or not content.strip():
        raise ValueError("content must be non-empty text.")
    content = content.replace("\r\n", "\n").replace("\r", "\n")
    if len(content) > MAX_TEXT:
        raise ValueError(f"content is too long ({len(content):,} characters; limit {MAX_TEXT:,}).")
    texts = _engine_texts(sb)
    old = texts.get(name)
    if old is not None and old.strip() == content.strip():
        return {
            "changed": False,
            "file": name,
            "message": "No change: the new content is identical to the current version.",
        }
    note = (note or "").strip() or "Published from Claude Cowork"
    ver = updates.save_version(sb, name, content, ACTOR, note, None, str(SKILL_DIR))
    updates.log_change(
        sb, ACTOR, None, "PUBLISH", name, f"Published via Cowork connector: {note}",
        {"version": ver, "chars": len(content)},
    )
    return {
        "changed": True,
        "file": name,
        "version": ver,
        "engine_stamp": updates.skill_stamp(sb),
        "message": f"Published {name} as version {ver}. Employees get it on their next page load.",
    }


def _ints(v):
    if v is None:
        return None
    out = []
    for x in v:
        try:
            out.append(int(x))
        except Exception:
            pass
    return out


def _proposal_summary(prop):
    se = []
    for i, e in enumerate(prop.get("skill_edits") or []):
        se.append({
            "index": i, "file": e.get("file"), "ok": bool(e.get("_ok")),
            "problem": e.get("_problem") or "", "reason": e.get("reason") or "",
            "old_preview": str(e.get("old_str") or "")[:300],
            "new_preview": str(e.get("new_str") or "")[:300],
        })
    lu = []
    for i, u in enumerate(prop.get("ledger_updates") or []):
        lu.append({
            "index": i, "sheet": u.get("sheet"), "row_no": u.get("row_no"), "column": u.get("column"),
            "new_value": str(u.get("new_value", ""))[:200], "ok": bool(u.get("_ok")),
            "problem": u.get("_problem") or "", "reason": u.get("reason") or "",
        })
    ln = []
    for i, u in enumerate(prop.get("ledger_new_rows") or []):
        ln.append({
            "index": i, "sheet": u.get("sheet"), "data": u.get("data") or {},
            "ok": bool(u.get("_ok")), "problem": u.get("_problem") or "",
            "reason": u.get("reason") or "",
        })
    return {
        "summary": prop.get("summary", ""),
        "relevance": prop.get("relevance", ""),
        "in_force_date": prop.get("in_force_date", ""),
        "lib_file": prop.get("lib_file", ""),
        "notes_for_advocate": prop.get("notes_for_advocate") or [],
        "skill_edits": se,
        "ledger_updates": lu,
        "ledger_new_rows": ln,
    }


# ------------------------------------------------------------------ tools: engine files
@mcp.tool()
def get_status() -> dict:
    """Show what the FASSI audit app currently holds: engine files and their current versions, regulation library size, control ledger sheets and recent change-log entries. Call this first to see the app state."""
    sb = _sb()
    texts = _engine_texts(sb)
    files = []
    for n in sorted(texts, key=_order):
        cur = _current_version(sb, n)
        files.append({
            "file": n, "chars": len(texts[n]),
            "version": cur["version"] if cur else "repository",
            "updated_at": (cur or {}).get("created_at"),
            "updated_by": (cur or {}).get("created_by"),
            "note": (cur or {}).get("note"),
        })
    try:
        lf = sb.table("library_files").select("pages").execute().data
        library = {"files": len(lf), "pages": sum(int(x.get("pages") or 0) for x in lf)}
    except Exception as e:
        library = {"error": str(e)}
    try:
        sh = updates._all(sb, "ledger_sheets", "sheet,headers")
        ledger = {"sheets": [{"sheet": s["sheet"], "columns": len(s.get("headers") or [])} for s in sh]}
    except Exception as e:
        ledger = {"error": str(e)}
    try:
        recent = (
            sb.table("change_log")
            .select("id,created_at,username,action,target,summary")
            .order("id", desc=True).limit(12).execute().data
        )
    except Exception:
        recent = []
    return {
        "engine_stamp": updates.skill_stamp(sb),
        "engine_files": files,
        "library": library,
        "ledger": ledger,
        "recent_changes": recent,
    }


@mcp.tool()
def get_skill_file(file_name: str) -> dict:
    """Read the current text and version of one engine file (e.g. 02_schedules.md or 06_reference_data.xlsx). Use this before editing so the change is based on the current app text."""
    sb = _sb()
    name = _clean_name(file_name)
    texts = _engine_texts(sb)
    if name not in texts:
        raise ValueError(f"Unknown engine file: {name}")
    cur = _current_version(sb, name) or {}
    return {
        "file": name,
        "version": cur.get("version", "repository"),
        "updated_at": cur.get("created_at"),
        "updated_by": cur.get("created_by"),
        "note": cur.get("note"),
        "chars": len(texts[name]),
        "content": texts[name],
    }


@mcp.tool()
def publish_skill_file(file_name: str, content: str, note: str = "") -> dict:
    """Publish a changed engine markdown file (for example 01_provisions.md, 02_schedules.md, 03_checklist.md) to the FASSI web app. Pass the COMPLETE new file text. Creates a new current version and logs the change; employees get it on their next page load. For the reference workbook use publish_reference_data instead."""
    return _publish(file_name, content, note)


@mcp.tool()
def publish_reference_data(content: str, note: str = "") -> dict:
    """Publish the complete text of the reference data workbook (06_reference_data.xlsx) to the FASSI web app. Use the same text format the app uses: a line '## Sheet: <name>' before each sheet, then one row per line with cells separated by ' | '. Creates a new current version."""
    return _publish(updates.REFERENCE_NAME, content, note)


@mcp.tool()
def list_skill_versions(file_name: str) -> dict:
    """List the published versions of one engine file (newest first) so an earlier version can be restored."""
    sb = _sb()
    name = _clean_name(file_name)
    rows = (
        sb.table("skill_versions")
        .select("id,version,created_at,created_by,note,is_current")
        .eq("file_name", name).order("version", desc=True).limit(50).execute().data
    )
    return {"file": name, "versions": rows}


@mcp.tool()
def restore_skill_version(file_name: str, version: int) -> dict:
    """Restore an earlier published version of one engine file as a new current version."""
    sb = _sb()
    name = _clean_name(file_name)
    rows = (
        sb.table("skill_versions")
        .select("content,version")
        .eq("file_name", name).eq("version", int(version)).limit(1).execute().data
    )
    if not rows:
        raise ValueError(f"{name} version {version} was not found.")
    ver = updates.save_version(
        sb, name, rows[0]["content"], ACTOR,
        f"Restored version {version} from Claude Cowork", None, str(SKILL_DIR),
    )
    updates.log_change(
        sb, ACTOR, None, "RESTORE", name,
        f"Restored version {version} via connector as version {ver}",
    )
    return {
        "changed": True, "file": name, "version": ver,
        "engine_stamp": updates.skill_stamp(sb),
        "message": f"Restored {name} to version {version} as new version {ver}.",
    }


@mcp.tool()
def search_library(query: str, n: int = 6) -> dict:
    """Search the regulation library (PDF pages stored in the app) for a phrase or provision. Returns matching file names, PDF page numbers and a short text extract."""
    sb = _sb()
    q = " ".join((query or "").split())
    if not q:
        raise ValueError("query must not be empty.")
    n = max(1, min(int(n or 6), 10))
    rows = sb.rpc("search_library", {"q": q, "n": n}).execute().data
    return {
        "query": q,
        "results": [
            {"file": r.get("file"), "page": r.get("page"),
             "text": str(r.get("text") or "")[:1500]}
            for r in rows
        ],
    }


# ------------------------------------------------------------------ tools: ledger
@mcp.tool()
def get_ledger_sheet(sheet: str = "", limit: int = 300) -> dict:
    """Read the control ledger: with no sheet name, list the sheets and columns; with a sheet name, return that sheet's rows (up to limit rows)."""
    sb = _sb()
    sheets = updates._all(sb, "ledger_sheets", "sheet,headers")
    if not sheet:
        return {"sheets": [{"sheet": s["sheet"], "columns": s.get("headers") or []} for s in sorted(sheets, key=lambda x: x.get("position") or 0)]}
    heads = {s["sheet"]: s.get("headers") or [] for s in sheets}
    if sheet not in heads:
        raise ValueError(f"Ledger sheet not found: {sheet}. Sheets: {', '.join(heads)}")
    rows = sorted(updates._all(sb, "ledger_rows", "row_no,data", sheet=sheet), key=lambda r: r["row_no"])
    lim = max(1, min(int(limit or 300), 1000))
    return {
        "sheet": sheet,
        "columns": heads[sheet],
        "total_rows": len(rows),
        "rows": [{"row_no": r["row_no"], **(r.get("data") or {})} for r in rows[:lim]],
    }


@mcp.tool()
def update_ledger_cell(sheet: str, row_no: int, column: str, new_value: str, reason: str = "") -> dict:
    """Change one cell of an existing control ledger row and log the change."""
    sb = _sb()
    sheets = updates._all(sb, "ledger_sheets", "sheet,headers")
    heads = {s["sheet"]: s.get("headers") or [] for s in sheets}
    if sheet not in heads:
        raise ValueError(f"Ledger sheet not found: {sheet}. Sheets: {', '.join(heads)}")
    if column not in heads[sheet]:
        raise ValueError(f"Column '{column}' not found in sheet '{sheet}'. Columns: {', '.join(heads[sheet])}")
    r = sb.table("ledger_rows").select("data").eq("sheet", sheet).eq("row_no", int(row_no)).execute().data
    if not r:
        raise ValueError(f"Ledger row {row_no} not found in sheet '{sheet}'.")
    d = r[0]["data"] or {}
    before = d.get(column, "")
    d[column] = str(new_value)
    sb.table("ledger_rows").update({"data": d}).eq("sheet", sheet).eq("row_no", int(row_no)).execute()
    updates.log_change(
        sb, ACTOR, None, "PUBLISH", f"ledger {sheet}#{row_no}",
        f"{column} updated via Cowork connector",
        {"before": before, "after": str(new_value), "reason": reason},
    )
    return {"updated": True, "sheet": sheet, "row_no": int(row_no), "column": column,
            "before": before, "after": str(new_value)}


@mcp.tool()
def add_ledger_row(sheet: str, data: dict[str, str], reason: str = "") -> dict:
    """Add a new row to an existing control ledger sheet. data is an object mapping column names (from get_ledger_sheet) to values."""
    sb = _sb()
    sheets = updates._all(sb, "ledger_sheets", "sheet,headers")
    heads = {s["sheet"]: s.get("headers") or [] for s in sheets}
    if sheet not in heads:
        raise ValueError(f"Ledger sheet not found: {sheet}. Sheets: {', '.join(heads)}")
    if not isinstance(data, dict) or not data:
        raise ValueError("data must be an object of column: value.")
    bad = [k for k in data if k not in heads[sheet]]
    if bad:
        raise ValueError(f"Unknown columns for sheet '{sheet}': {', '.join(bad)}. Columns: {', '.join(heads[sheet])}")
    last = sb.table("ledger_rows").select("row_no").eq("sheet", sheet).order("row_no", desc=True).limit(1).execute().data
    row_no = (int(last[0]["row_no"]) + 1) if last else 1
    clean = {k: str(v) for k, v in data.items()}
    sb.table("ledger_rows").insert({"sheet": sheet, "row_no": row_no, "data": clean}).execute()
    updates.log_change(
        sb, ACTOR, None, "PUBLISH", f"ledger {sheet}",
        "New row added via Cowork connector", {"row_no": row_no, "data": clean, "reason": reason},
    )
    return {"added": True, "sheet": sheet, "row_no": row_no, "data": clean}


# ------------------------------------------------------------------ tools: new instrument PDFs
def _download_pdf(url):
    url = (url or "").strip()
    p = urllib.parse.urlparse(url)
    if p.scheme not in ("http", "https") or not p.netloc:
        raise ValueError("url must be a full http(s) URL.")
    req = urllib.request.Request(
        url, headers={"User-Agent": "FASSI-Publisher/1.0", "Accept": "application/pdf,*/*"}
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            data = r.read(MAX_PDF_BYTES + 1)
    except Exception as e:
        raise ValueError(f"Could not download {url}: {e}")
    if len(data) > MAX_PDF_BYTES:
        raise ValueError(f"PDF is larger than {MAX_PDF_BYTES // (1024 * 1024)} MB.")
    if not data[:5] == b"%PDF-":
        raise ValueError("The URL did not return a PDF file.")
    return data


@mcp.tool()
def add_instrument_from_url(url: str, title: str, instrument_date: str = "", routing: str = "BOTH", note: str = "") -> dict:
    """Download a regulation/notification PDF from a URL and add it to the app's updates inbox (pending). Then use draft_update to propose engine/ledger changes, and apply_update to apply them. routing is NUTRA, BOTH or FMCG."""
    title = (title or "").strip()
    if not title:
        raise ValueError("title is required.")
    routing = (routing or "BOTH").strip().upper()
    if routing not in ("NUTRA", "BOTH", "FMCG"):
        routing = "BOTH"
    data = _download_pdf(url)
    sb = _sb()
    pages = updates.pdf_pages(data)
    text = "\n".join(f"--- PDF page {n} ---\n{t}" for n, t in pages)
    fname = os.path.basename(urllib.parse.urlparse(url).path) or (updates._safe(title) + ".pdf")
    if not fname.lower().endswith(".pdf"):
        fname += ".pdf"
    path = f"{datetime.datetime.now():%Y%m%d_%H%M%S}_{updates._safe(fname)}"
    sb.storage.from_("inbox").upload(path, data, {"content-type": "application/pdf"})
    row = sb.table("updates_inbox").insert({
        "created_by": ACTOR, "title": title, "instrument_date": (instrument_date or "").strip(),
        "routing": routing, "note": note or "", "file_name": fname, "storage_path": path,
        "text": text, "source_url": url,
    }).execute().data[0]
    updates.log_change(sb, ACTOR, row["id"], "INBOX", title, f"Added from URL via Cowork connector, routing {routing}")
    real_chars = sum(len(t) for _, t in pages)
    return {
        "inbox_id": row["id"],
        "pages": len(pages),
        "text_chars": real_chars,
        "warning": ("Almost no text was found in this PDF. It may be scanned; a proposal drafted from it may be incomplete."
                    if real_chars < 200 else ""),
        "next_step": f"Call draft_update(inbox_id={row['id']}) to read the instrument against the engine files.",
    }


@mcp.tool()
def draft_update(inbox_id: int) -> dict:
    """Read an instrument from the updates inbox against the current engine files and control ledger and return the proposed changes (not applied yet). Use the returned index numbers with apply_update."""
    sb = _sb()
    iid = int(inbox_id)
    row = sb.table("updates_inbox").select("id,status").eq("id", iid).execute().data
    if not row:
        raise ValueError(f"Inbox item {iid} was not found.")
    ctx = {"api_key": _api_key(), "model": MODEL, "skill_dir": str(SKILL_DIR)}
    prop = updates.draft(sb, iid, ctx)
    return {"inbox_id": iid, **_proposal_summary(prop)}


@mcp.tool()
def apply_update(inbox_id: int, approve_note: str = "", skill_edit_indices: list[int] | None = None, ledger_update_indices: list[int] | None = None, ledger_new_row_indices: list[int] | None = None) -> dict:
    """Apply a proposed update from the updates inbox: files the PDF in the library, publishes the engine file edits and updates ledger rows, then logs it. If no index lists are given, all valid proposed changes are applied. If no proposal exists yet it is drafted first."""
    sb = _sb()
    iid = int(inbox_id)
    rows = sb.table("updates_inbox").select("*").eq("id", iid).execute().data
    if not rows:
        raise ValueError(f"Inbox item {iid} was not found.")
    row = rows[0]
    if row.get("status") == "applied":
        raise ValueError(f"Inbox item {iid} was already applied.")
    if row.get("routing") == "FMCG":
        raise ValueError("This instrument is routed FMCG only and does not go into this engine.")
    prop = row.get("proposal")
    if not isinstance(prop, dict):
        ctx = {"api_key": _api_key(), "model": MODEL, "skill_dir": str(SKILL_DIR)}
        prop = updates.draft(sb, iid, ctx)
    for key in ("skill_edits", "ledger_updates", "ledger_new_rows"):
        prop.setdefault(key, [])
    items = prop["skill_edits"] + prop["ledger_updates"] + prop["ledger_new_rows"]
    if any("_ok" not in e for e in items):
        prop = updates.validate(sb, prop, str(SKILL_DIR))
        sb.table("updates_inbox").update({"proposal": prop}).eq("id", iid).execute()

    def pick(ids, lst):
        valid = [i for i, e in enumerate(lst) if e.get("_ok")]
        if ids is None:
            return valid
        wanted = _ints(ids) or []
        return [i for i in wanted if i in valid]

    ed = pick(skill_edit_indices, prop["skill_edits"])
    lu = pick(ledger_update_indices, prop["ledger_updates"])
    ln = pick(ledger_new_row_indices, prop["ledger_new_rows"])
    note = (approve_note or "").strip() or "Applied from Claude Cowork connector"
    res = updates.apply_update(sb, row, prop, ed, lu, ln, ACTOR, note, str(SKILL_DIR))
    return {
        "inbox_id": iid,
        "applied": res,
        "engine_stamp": updates.skill_stamp(sb),
        "message": "Applied. Employees get the new engine version on their next page load.",
    }


# ------------------------------------------------------------------ HTTP app with bearer-token gate
class _Gate(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        if request.url.path == "/health":
            return JSONResponse({"ok": True, "service": "fassi-publisher"})
        auth = request.headers.get("authorization", "")
        api_key = request.headers.get("x-api-key", "")
        query_token = request.query_params.get("token", "")
        expected = f"Bearer {TOKEN}"
        ok = bool(TOKEN) and (
            hmac.compare_digest(auth, expected)
            or hmac.compare_digest(api_key, TOKEN)
            or hmac.compare_digest(query_token, TOKEN)
        )
        if not ok:
            return JSONResponse(
                {"error": "unauthorized"}, status_code=401,
                headers={"WWW-Authenticate": "Bearer"},
            )
        return await call_next(request)


def build_app():
    app = mcp.streamable_http_app(
        streamable_http_path="/mcp",
        stateless_http=True,
        max_request_body_size=16 * 1024 * 1024,
        host="0.0.0.0",
    )
    app.add_middleware(_Gate)
    return app


def main():
    import sys
    if "--stdio" in sys.argv:  # local fallback when a connector UI cannot send a bearer header
        mcp.run(transport="stdio")
        return
    if not TOKEN:
        raise SystemExit("MCP_TOKEN is not set. Set a long random secret in the environment.")
    app = build_app()
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")


if __name__ == "__main__":
    main()

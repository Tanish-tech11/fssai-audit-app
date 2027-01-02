"""Starts the FASSI Publisher with extra add/remove tools. mcp_server.py stays unchanged.

Render start command:  python run_server.py
"""
import re

import mcp_server as s
import updates

mcp = s.mcp
_base_known_files = s._known_files


def _known_files():
    """Repository files plus files that were added through an approved proposal."""
    names = _base_known_files()
    names.update(updates.skill_overlay(s._sb()))
    return names


s._known_files = _known_files


@mcp.tool()
def add_skill_file(file_name: str, content: str, note: str = "") -> dict:
    """Submit a NEW engine .md file (name like 08_client_instructions.md) as a pending proposal for admin approval."""
    sb = s._sb()
    name = (file_name or "").strip()
    if not re.fullmatch(r"[0-9]{2}[A-Za-z]?_[0-9A-Za-z_-]{1,60}\.md", name):
        raise ValueError("Use a name like 08_client_instructions.md")
    if name in _known_files():
        raise ValueError(f"{name} already exists. Use edit_skill_file or publish_skill_file.")
    content = (content or "").replace("\r\n", "\n").replace("\r", "\n")
    if not content.strip() or len(content) > s.MAX_TEXT:
        raise ValueError("content is empty or too long.")
    if any(p["file_name"] == name for p in updates.list_proposals(sb, "pending")):
        raise ValueError(f"A proposal for {name} is already pending.")
    row = sb.table("skill_proposals").insert({
        "file_name": name, "base_version": "repository", "content": content,
        "note": note or "New file", "proposed_by": s.ACTOR, "status": "pending",
    }).execute().data[0]
    updates.log_change(sb, s.ACTOR, None, "PROPOSE", name, "New file, pending approval", {"proposal_id": row["id"]})
    return {"status": "pending_approval", "proposal_id": row["id"], "file": name}


@mcp.tool()
def remove_skill_file(file_name: str, base_version: str, note: str = "") -> dict:
    """Submit removal of one engine .md file as a pending proposal. Ask the user to confirm first."""
    sb = s._sb()
    name = s._clean_name(file_name, allow_xlsx=False)
    return updates.propose_version(sb, name, "", s.ACTOR, note or "Remove file", base_version,
                                   str(s.SKILL_DIR), allow_large_change=True)


@mcp.tool()
def delete_ledger_row(sheet: str, row_no: int, confirm: bool = False, reason: str = "") -> dict:
    """Delete one ledger row immediately. Show the row to the user first, then call with confirm=True."""
    sb = s._sb()
    r = sb.table("ledger_rows").select("data").eq("sheet", sheet).eq("row_no", int(row_no)).execute().data
    if not r:
        raise ValueError("Row not found.")
    if not confirm:
        return {"deleted": False, "row": r[0]["data"], "message": "Confirm with the user first."}
    updates.log_change(sb, s.ACTOR, None, "PUBLISH", f"ledger {sheet}#{row_no}",
                       reason or "Row deleted", {"before": r[0]["data"]})
    sb.table("ledger_rows").delete().eq("sheet", sheet).eq("row_no", int(row_no)).execute()
    return {"deleted": True, "sheet": sheet, "row_no": int(row_no)}


@mcp.tool()
def remove_library_file(file: str, confirm: bool = False) -> dict:
    """Permanently remove one PDF from the library (exact name from search_library). Use confirm=True only after the user agrees."""
    sb = s._sb()
    r = sb.table("library_files").select("file,pages").eq("file", file).execute().data
    if not r:
        raise ValueError("Library file not found.")
    if not confirm:
        return {"deleted": False, "found": r[0], "message": "This is permanent. Confirm with the user first."}
    sb.table("library_pages").delete().eq("file", file).execute()
    sb.table("library_files").delete().eq("file", file).execute()
    updates.log_change(sb, s.ACTOR, None, "PUBLISH", file, "Removed from the library")
    return {"deleted": True, "file": file}


if __name__ == "__main__":
    s.main()

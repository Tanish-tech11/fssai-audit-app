"""FSSAI Nutraceutical Label Audit - web app (Streamlit + Claude API)."""
import base64, datetime, hashlib, hmac, html, io, json, os, re, secrets as pysecrets, tempfile
from pathlib import Path

import anthropic
import streamlit as st
import streamlit.components.v1 as components

import fullreport
import labelart
import ingest
import labelgen
import libcheck
import claude_client
import updates
import ui_theme

BASE = Path(__file__).parent
SKILL_DIR = Path(os.getenv("SKILL_DIR", BASE / "skills" / "fssai-label-audit"))
MODEL = os.getenv("ANTHROPIC_MODEL", "claude-opus-5-5")
MAX_OUT = int(os.getenv("MAX_OUTPUT_TOKENS", "128000" if "opus" in MODEL else "64000"))
MAX_CTX = int(os.getenv("MAX_CONTEXT_TOKENS", "800000"))
# Opus 5.5 always thinks (adaptive). Depth is set with effort: low, medium, high, xhigh, max.
EFFORT = os.getenv("AUDIT_EFFORT", "xhigh").strip().lower()
if EFFORT not in ("low", "medium", "high", "xhigh", "max"):
    EFFORT = "xhigh"
EXCLUDE = {x.strip() for x in os.getenv("EXCLUDE_FILES", "").split(",") if x.strip()}
SKIP_SHEETS = [x.strip().lower() for x in os.getenv("SKIP_SHEETS", "schedule").split(",") if x.strip()]
MAX_UPLOAD_MB = 30

WRAPPER = """You are the FSSAI Label Audit Engine running inside a web application. The reference files that follow are your skill (00_SKILL.md to 05_templates.md, plus reference data). Follow them for method, checklist, severity, composition rationality test, exposure and tone.

Environment overrides for this web app. These win over the skill wherever they conflict:
1. There is no file system, no Projects tool, no computer link, no OCR tool and no other skill. Ignore every Windows path and every instruction to read, save or build files. Read the label directly from the uploaded images or PDFs.
2. The legal library (the PDFs in folders 01 to 11) and the control ledger are NOT available here. Cite a provision only from the reference files given to you, with the library page numbers they carry. Anything you cannot confirm from them is marked UTV or unverified. Never cite from memory. Never invent or infer a Schedule entry.
3. Do not run 07_report_builder.py and do not produce marked or corrected artwork images. Write the report as Markdown with these sections in order: 1 Product identification; 2 Executive position; 3 Deficiency schedule (table with columns Sr., As printed, Deficiency, Provision (N22 and N16), Severity as Critical, Major or Minor, Correction); 4 Online listing findings (only if listing text was supplied); 5 Composition and rationality (ingredient table, dose reconciliation, conclusion); 6 Checklist status (every point NC, C, UTV or NA, compact table grouped by Block); 7 Unable to verify; 8 Exposure under the four heads and the forum map; 9 Recommended course; 10 Corrected wording for each finding; 11 Suggested compliant label text (changed text inside [[double square brackets]]); 12 Sources relied on, verified and unverified.
4. Never certify a label as compliant. No em dashes. Write in English. Use the audit date given by the user."""

JSON_SPEC = """Return ONE JSON object only, with no text before or after it and no code fences. The app builds the Word report from it, so every key below must be present (use empty strings or empty lists where nothing applies). Keys: "product" (string); "client" (string); "identification" (list of [particular, as found] pairs); "executive" (string, the executive position); "findings" (list, most serious first, one object per deficiency, each with: "page" (integer, page number of the artwork as listed in the user message), "anchor" (the exact words as printed on the label where the defect sits, copied letter for letter, 3 to 12 words; empty if the item is missing), "box_norm" ([x0, y0, x1, y1] as fractions 0 to 1 of the page width and height, read from the grid view of the page; your best estimate of the area; for a missing mandatory item the place where it should be), "missing" (true if a mandatory item is absent), "sev" ("Critical", "Major" or "Minor"), "printed" (what is printed, short), "deficiency", "prov" (provision in N22 and N16 from the reference files), "fix" (the correction), "over" (short corrected wording to show inside the blue box, optional), "search_terms" (list of 2 or 3 short phrases of 3 to 8 words that the regulation text itself would contain for the provision relied on, used to find that page in the official library)); "online" ({"intro": string, "rows": [{"where","shown","defect","sev","fix"}]}, rows only if listing text was supplied); "composition" ({"rows": [[ingredient, per unit, schedule and entry (N22; N16), permitted range, marker required, marker declared]]}); "reconciliation" ({"rows": [[ingredient, per unit, schedule, floor per day, ceiling per day, units min, units max]], "evidence": string, "conclusion": string}); "verification" (list of [point, provision, document or check required, from whom]); "exposure" (object with the keys "FSS Act, 2006", "Drugs and Magic Remedies Act, 1954", "Consumer Protection Act, 2019 and E-Commerce Rules", "Legal Metrology Act, 2009 and Rules", "Forum map", each a list of paragraph strings); "course" (list of paragraph strings, the recommended course); "label" (list of panels {"panel": name, "lines": list of lines, each line a list of [text, bold 0 or 1, changed 0 or 1] segments}, the suggested compliant label with changed text flagged 1); "sources_verified" (list of [provision, library file and page as given in the reference files]); "sources_unverified" (list of strings). Do not add a checklist table in this mode. Findings must cover every defect the checklist and composition audit produce. Keep the JSON compact so that it is not cut off: at most 30 findings (merge related ones), "printed" at most 25 words, "deficiency" and "fix" at most 45 words each, "over" at most 20 words, "prov" at most 30 words; the composition and reconciliation tables only for ingredients that matter; the suggested label only for the panels that change, with short lines."""
WRAPPER_FULL = re.sub(r"\n3\. .*?\n4\.", lambda m: "\n3. " + JSON_SPEC + "\n4.", WRAPPER, flags=re.S)

LABEL_SPEC = """You are now preparing the corrected label artwork. The user message holds the label (images or PDF), the list of artwork pages and the final audit report (as JSON or as text). Return ONE JSON object only, with no text outside it: {"edits": [...], "notes": [...]}. Each edit changes one place on the artwork so that the findings are cured.
Rules: change only what a finding supports; keep the pack's own wording where it already meets the requirement in substance; add nothing the label did not say and no finding calls for; never invent a figure, licence number, date, address, claim or certificate: write [ ] where a figure must come from the formulation sheet or an analytical report. No em dashes.
Edit fields: "type" ("text", "table", "veg_mark" or "remove"); "mode" ("replace" for text that exists on the label, "add" for a mandatory item that is missing); "page" (integer, as listed); "anchor" (for replace: the exact words printed at the start of the text block to be replaced, copied letter for letter, 3 to 12 words; empty for add); "region_norm" ([x0, y0, x1, y1] as fractions 0 to 1 of the page width and height: for replace, tight around the WHOLE text block that is replaced; for add, an empty area of the same panel big enough for the text, clear of logos, QR codes and graphics). For type text: "text" (the new wording, \n for line breaks), "bold" (true or false), "align" ("left" or "center"). For type table: "rows" (list of rows, each a list of cell strings, first row the header). For type veg_mark: "variant" ("veg" or "non_veg") and region_norm tight around the existing mark.
For type remove: "region_norm" tight around a seal, logo, claim or device that a finding says must be deleted (add "anchor" if it is printed text); use it only when a finding requires the deletion. Read every region_norm from the grid view that accompanies each page. The app cannot draw logos, seals, QR codes or photographs: do not add or change them. Put in "notes" what a designer must do by hand (for example remove a certification seal, replace a logo). Keep each new text short enough for its region, and do not rewrite paragraphs that need no change."""
NEWLABEL_SPEC = """There is NO label yet. Build the compliant label from the case documents and the pasted case details. Return ONE JSON object only, with no text outside it, with two keys.
"case_review": {"summary": string (3 to 6 sentences: what the product is and the main points), "composition_findings": list of {"ingredient","issue","provision","action"} for every ingredient or quantity that raises a problem (Schedule entry, plant part, permitted range, marker, source, one RDA ceiling, dose reconciliation at the daily dose, animal origin), "daily_dose": string (the daily dose and whether every ingredient fits its permitted range at that dose), "claims_decisions": list of {"claim","decision" ("keep", "change" or "remove"),"reason"} for every claim the client proposes, "assumptions": list of strings, "open_points": list of strings (what the client must still give).}
"label": {"brand": string, "category": string (a prescribed category term, capital letters), "descriptor": string (the name of the food with its actives and dosage form), "target_group": string, "veg": "veg" or "non_veg" (decided from every ingredient and the capsule shell, animal-source vitamin D3 included), "claims": list of strings (only claims that may stay), "net_quantity": string, "colors": {"primary": "#RRGGBB", "accent": "#RRGGBB"} (use the brand colours if the case gives them, else a calm professional pair; primary must be dark), "nutrition": {"heading": string (per tablet or capsule, serving size, servings per pack), "rows": list of [nutrient, per serve, per cent RDA] with energy, protein, carbohydrate, total sugars, added sugars, total fat, saturated fat, trans fat, sodium, then every vitamin, mineral and active, "footnote": string}, "ingredients": string (descending order, additives with INS numbers, botanical names with the part used, source of every mineral and vitamin), "statements": list of strings (every mandatory advisory statement in the prescribed wording, starting with NOT FOR MEDICINAL USE, recommended usage as a quantity, duration of usage, do not exceed the recommended daily usage, the warnings and Schedule cautions, not a substitute for a varied diet, out of reach of children, and the allergen statement where needed), "storage": string, "manufacturer": string ("Manufactured by", full name and address, licence number), "marketer": string, "consumer_care": string (name, address, telephone, e-mail), "price_lines": list of strings (the Maximum Retail Price line must say inclusive of all taxes, and the unit sale price line), "date_lines": ["Batch No.:", "Mfg. Date:", "Exp. Date:"]}.
Rules: use only what the case gives. Never invent a figure, licence number, address, date, claim or certificate: write [ ] where a figure or detail is missing. Do arithmetic yourself: energy from the macros (4, 4 and 9 kcal per g), per cent RDA against the ICMR-NIN 2020 figure in the reference data on the same basis for every row, the unit sale price from the price and the number of units. Do not put a claim on the label that the checklist does not allow; list it under claims_decisions with the reason. A cut-off figure that cannot be corrected on the label (for example a dose above the permitted range) is not hidden: put the issue in composition_findings and open_points, and show [ ] on the label. Certification seals such as GMP or US FDA registered are not put on the label unless the case gives a current certificate from a named body. No em dashes."""
WRAPPER_NEWLABEL = re.sub(r"\n3\. .*?\n4\.", lambda m: "\n3. " + NEWLABEL_SPEC + "\n4.", WRAPPER, flags=re.S)
WRAPPER_LABEL = re.sub(r"\n3\. .*?\n4\.", lambda m: "\n3. " + LABEL_SPEC + "\n4.", WRAPPER, flags=re.S)


APP_TITLE = os.getenv("APP_TITLE", "FSSAI NUTRACEUTICAL LABELLING PROJECT")
APP_DESC = os.getenv("APP_DESCRIPTION", "Label audit system for nutraceutical products and food supplements, to find the mistakes in their labelling.")
REVISE_EFFORT = os.getenv("REVISE_EFFORT", "medium").strip().lower()
APP_VERSION = "2026-11-23 full report every time"
LABEL_EFFORT = os.getenv("LABEL_EFFORT", "medium").strip().lower()
EFFORT_NAMES = {"low": "Low", "medium": "Medium", "high": "High", "xhigh": "Extra", "max": "Max"}

CSS = ui_theme.CSS


def ago(iso):
    try:
        t = datetime.datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
        if t.tzinfo is None:
            t = t.replace(tzinfo=datetime.timezone.utc)
        sec = (datetime.datetime.now(datetime.timezone.utc) - t).total_seconds()
    except Exception:
        return ""
    if sec < 90:
        return "just now"
    if sec < 3600:
        return f"{int(sec // 60)} minutes ago"
    if sec < 86400:
        return f"{int(sec // 3600)} hours ago"
    if sec < 86400 * 14:
        return f"{int(sec // 86400)} days ago"
    return t.strftime("%d %b %Y")


def model_label():
    parts = MODEL.replace("claude-", "").split("-")
    name = parts[0].capitalize() + (" " + ".".join(parts[1:]) if len(parts) > 1 else "")
    return f"{name} {EFFORT_NAMES.get(EFFORT, EFFORT)}"


def _parent_js(js, nonce=None):
    """Run a small script in the parent Streamlit page (progressive enhancement only)."""
    tag = f"<!--{nonce}-->" if nonce is not None else ""
    try:
        components.html(f"<script>try{{(function(){{{js}}})();}}catch(e){{}}</script>{tag}", height=0, width=0)
    except Exception:
        pass


def page_head(overline, title_html, lede, right_html=""):
    st.markdown(
        f'<div class="page-head"><div><div class="overline">{overline}</div><h1>{title_html}</h1>'
        f'<p class="lede">{lede}</p></div>{right_html}</div>',
        unsafe_allow_html=True,
    )


# ------------------------------------------------------------------ skill loading
def _order(p):
    name = Path(p).name
    m = re.match(r"(\d+)([A-Za-z]?)", name)
    return (int(m.group(1)), m.group(2)) if m else (999, name)


@st.cache_resource
def load_skill(stamp=""):
    texts = {p.name: p.read_text(encoding="utf-8", errors="ignore") for p in SKILL_DIR.glob("*.md")}
    xl_override = None
    d = db()
    if d is not None:
        # Raises on a database failure so an old repository copy is never silently audited instead.
        overlay = updates.skill_overlay(d)  # engine files changed through APPLY or the Cowork connector
        xl_override = overlay.pop(updates.REFERENCE_NAME, None)
        texts.update(overlay)
    parts = [(n, texts[n]) for n in sorted(texts, key=_order) if n not in EXCLUDE]
    xl = SKILL_DIR / updates.REFERENCE_NAME
    if xl_override is not None:
        if xl.name not in EXCLUDE:  # reference data published as current version in Supabase
            parts.append((xl.name, xl_override))
    elif xl.exists() and xl.name not in EXCLUDE:
        try:
            import openpyxl
            wb = openpyxl.load_workbook(xl, read_only=True, data_only=True)
            out = []
            for ws in wb.worksheets:
                if any(s in ws.title.lower() for s in SKIP_SHEETS):
                    continue
                out.append(f"## Sheet: {ws.title}")
                for row in ws.iter_rows(values_only=True):
                    if any(c is not None for c in row):
                        out.append(" | ".join("" if c is None else str(c) for c in row))
            parts.append((xl.name, "\n".join(out)))
        except Exception as e:  # keep app alive even if the sheet is odd
            parts.append((xl.name, f"[could not be read: {e}]"))
    text = "\n\n".join(f"=== FILE: {n} ===\n{t}" for n, t in parts)
    return text, [(n, len(t)) for n, t in parts]


# ------------------------------------------------------------------ database and login
@st.cache_resource
def db():
    url, key = os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_SERVICE_KEY")
    if not (url and key):
        return None
    try:
        from supabase import create_client
        return create_client(url, key)
    except Exception as e:
        raise RuntimeError(f"Supabase is configured but the database client could not be created: {e}") from e


def hash_pw(pw: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 200_000).hex()


def env_users():
    d = {}
    for item in os.getenv("APP_USERS", "").split(";"):
        if ":" in item:
            u, p = item.split(":", 1)
            d[u.strip()] = p.strip()
    return d


def authenticate(u, p):
    """Returns the role on success, else None. Database users first, APP_USERS as bootstrap."""
    d = db()
    if d:
        try:
            r = d.table("app_users").select("*").eq("username", u).execute().data
            if r:
                row = r[0]
                if row["active"] and hmac.compare_digest(hash_pw(p, row["salt"]), row["password_hash"]):
                    return row["role"]
                return None
        except Exception as e:
            st.warning(f"User database unavailable, using APP_USERS only. ({e})")
    env = env_users()
    if u in env and hmac.compare_digest(env[u].encode(), p.encode()):
        admins = {x.strip() for x in os.getenv("ADMIN_USERS", "").split(",")}
        return "admin" if u in admins else "user"
    return None


def platform_facts():
    stt = panel_stats()
    nfiles = len(list(SKILL_DIR.glob("*.md"))) + (1 if (SKILL_DIR / updates.REFERENCE_NAME).exists() else 0)
    return nfiles, stt.get("lib_files"), stt.get("rows")


def splash():
    nfiles, npdfs, nrows = platform_facts()
    st.markdown(ui_theme.splash_html(nfiles, npdfs, nrows), unsafe_allow_html=True)
    with st.container(key="splash_btn"):
        if st.button("Enter workspace", key="enter_ws"):
            st.session_state["splash_done"] = True
            st.rerun()


@st.dialog("About the practice", width="large")
def about_dialog():
    st.markdown(ui_theme.ABOUT_BODY, unsafe_allow_html=True)


def login():
    if st.session_state.get("user"):
        return True
    try:
        d = db()
    except Exception as e:
        st.error("The database is not reachable. Please try again or contact the administrator.")
        st.caption(str(e))
        return False
    if not d and not env_users():
        st.error("No users configured. The admin must set APP_USERS (or the Supabase settings).")
        return False
    nfiles, npdfs, nrows = platform_facts()
    st.markdown(ui_theme.login_left_html(nfiles, npdfs, nrows), unsafe_allow_html=True)
    err = st.session_state.get("login_err")
    with st.container(key="login_card"):
        st.markdown('<div class="login-eyebrow">Secure sign in</div>'
                    '<h2 class="login-h2">Welcome <em>back.</em></h2>'
                    '<p class="login-sub">Enter the user ID and password issued by your workspace administrator.</p>',
                    unsafe_allow_html=True)
        with st.form("login", clear_on_submit=False, border=False):
            u = st.text_input("User ID", key="login_user", placeholder="e.g. admin")
            p = st.text_input("Password", type="password", key="login_pass", placeholder="Enter password")
            st.checkbox("Keep me signed in on this device", value=True, key="remember")
            if err:
                st.markdown(f'<div class="login-err" role="alert">{err}</div>', unsafe_allow_html=True)
            ok = st.form_submit_button("Sign in", type="primary", width="stretch")
            st.markdown(ui_theme.LOGIN_SECURE, unsafe_allow_html=True)
    _parent_js(ui_theme.LOGIN_JS, st.session_state.get("login_nonce", 0))
    if ok:
        st.session_state["login_nonce"] = st.session_state.get("login_nonce", 0) + 1
        raw_u, raw_p = (u or "").strip(), p or ""
        if not raw_u or not raw_p:
            st.session_state["login_err"] = "Enter your user ID and password to continue."
            st.rerun()
        role = authenticate(raw_u, raw_p)
        if role:
            st.session_state.pop("login_err", None)
            st.session_state["user"], st.session_state["role"] = raw_u, role
            st.session_state["just_unlocked"] = True
            st.rerun()
        else:
            st.session_state["login_err"] = "Incorrect user ID or password."
            st.rerun()
    return False


# ------------------------------------------------------------------ markdown -> docx
def md_to_docx(md: str) -> bytes:
    from docx import Document
    from docx.enum.section import WD_ORIENT
    from docx.shared import Cm, Pt

    doc = Document()
    doc.styles["Normal"].font.name = "Times New Roman"
    doc.styles["Normal"].font.size = Pt(11)
    s = doc.sections[0]
    s.orientation = WD_ORIENT.LANDSCAPE
    s.page_width, s.page_height = Cm(29.7), Cm(21.0)
    s.left_margin = s.right_margin = Cm(2)

    def runs(p, text, size=None):
        for k, part in enumerate(re.split(r"\*\*(.+?)\*\*", text)):
            if part:
                r = p.add_run(part)
                r.bold = k % 2 == 1
                if size:
                    r.font.size = Pt(size)

    lines = md.splitlines()
    i = 0
    while i < len(lines):
        ln = lines[i].rstrip()
        if ln.strip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            if rows:
                n = max(len(r) for r in rows)
                tb = doc.add_table(rows=len(rows), cols=n)
                tb.style = "Table Grid"
                for ri, r in enumerate(rows):
                    for ci in range(n):
                        cell = tb.cell(ri, ci)
                        cell.text = ""
                        runs(cell.paragraphs[0], r[ci] if ci < len(r) else "", size=9)
                        if ri == 0:
                            for rn in cell.paragraphs[0].runs:
                                rn.bold = True
                doc.add_paragraph()
            continue
        m = re.match(r"(#{1,4})\s+(.*)", ln)
        if m:
            doc.add_heading(m.group(2).replace("**", ""), min(len(m.group(1)), 3))
        elif re.match(r"\s*[-*]\s+", ln):
            runs(doc.add_paragraph(style="List Bullet"), re.sub(r"^\s*[-*]\s+", "", ln))
        elif ln.strip():
            runs(doc.add_paragraph(), ln)
        i += 1
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


# ------------------------------------------------------------------ pages
DOCX_MT = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def page_users():
    d = db()
    rows = d.table("app_users").select("username,role,active,created_at").order("created_at").execute().data
    page_head("Access control", "Workspace <em>users.</em>",
              "Create accounts, reset passwords and control who can open this workspace.",
              f'<div class="head-meta"><div><strong>{len(rows)}</strong>accounts</div>'
              f'<div><strong>{sum(1 for r in rows if r.get("active"))}</strong>active</div></div>')
    st.dataframe(rows, width="stretch")
    me = st.session_state["user"]

    with st.form("add_user", clear_on_submit=True):
        st.markdown("**Add user**")
        c1, c2, c3 = st.columns(3)
        nu = c1.text_input("Username")
        npw = c2.text_input("Password (min 8 characters)", type="password")
        nr = c3.selectbox("Role", ["user", "admin"])
        if st.form_submit_button("Add user"):
            if not nu.strip() or len(npw) < 8:
                st.error("Username required and password must be at least 8 characters.")
            elif any(r["username"] == nu.strip() for r in rows):
                st.error("That username already exists.")
            else:
                salt = pysecrets.token_hex(16)
                d.table("app_users").insert({"username": nu.strip(), "salt": salt,
                    "password_hash": hash_pw(npw, salt), "role": nr, "active": True}).execute()
                st.success("User added.")
                st.rerun()

    names = [r["username"] for r in rows]
    if not names:
        return
    with st.form("manage_user"):
        st.markdown("**Reset password, deactivate or delete**")
        pick = st.selectbox("User", names)
        newpw = st.text_input("New password (leave blank to keep)", type="password")
        act = st.selectbox("Action", ["Reset password", "Deactivate", "Activate", "Delete"])
        if st.form_submit_button("Apply"):
            t = d.table("app_users")
            if pick == me and act in ("Deactivate", "Delete"):
                st.error("You cannot deactivate or delete your own account.")
            elif act == "Reset password":
                if len(newpw) < 8:
                    st.error("New password must be at least 8 characters.")
                else:
                    salt = pysecrets.token_hex(16)
                    t.update({"salt": salt, "password_hash": hash_pw(newpw, salt)}).eq("username", pick).execute()
                    st.success("Password updated.")
            elif act == "Delete":
                t.delete().eq("username", pick).execute()
                st.success("User deleted.")
                st.rerun()
            else:
                t.update({"active": act == "Activate"}).eq("username", pick).execute()
                st.success("Updated.")
                st.rerun()


def page_history():
    d = db()
    user, role = st.session_state["user"], st.session_state["role"]
    cols = "id,created_at,username,client,product,audit_date"
    has_path = True
    try:
        q = d.table("audits").select(cols + ",docx_path").order("created_at", desc=True).limit(200)
        if role != "admin":
            q = q.eq("username", user)
        rows = q.execute().data
    except Exception:
        has_path = False
        q = d.table("audits").select(cols).order("created_at", desc=True).limit(200)
        if role != "admin":
            q = q.eq("username", user)
        rows = q.execute().data
    stamp_txt = ("#" + str(st.session_state.get("engine_stamp"))) if st.session_state.get("engine_stamp") else "Repo"
    page_head("History", "Audit <em>archive.</em>",
              "Every report is stamped with the rule version that produced it, so a finding can always be traced back to the text in force on that date.",
              f'<div class="head-meta"><div><strong>{len(rows)}</strong>saved audits</div>'
              f'<div><strong>{stamp_txt}</strong>engine stamp</div></div>')
    if not rows:
        st.info("No saved audits yet.")
        return
    st.dataframe([{k: v for k, v in r.items() if k != "docx_path"} for r in rows], width="stretch")
    label = {r["id"]: f'#{r["id"]} | {r["created_at"][:16]} | {r["product"] or "-"} | {r["username"]}' for r in rows}
    ids = list(label)
    start = ids.index(st.session_state.get("open_id")) if st.session_state.get("open_id") in ids else 0
    pick = st.selectbox("Open a report", ids, index=start, format_func=lambda i: label[i])
    q2 = d.table("audits").select("report,product").eq("id", pick)
    if role != "admin":
        q2 = q2.eq("username", user)
    got = q2.execute().data
    if got:
        rep = got[0]["report"]
        nm = re.sub(r"[^A-Za-z0-9_-]+", "_", got[0]["product"] or "label") + "_Label_Audit_Report"
        d1, d2 = st.columns(2)
        stored = None
        path = next((r.get("docx_path") for r in rows if r["id"] == pick), None) if has_path else None
        if path:
            try:
                stored = d.storage.from_("reports").download(path)
            except Exception:
                stored = None
        d1.download_button("Download Word report", stored or md_to_docx(rep), f"{nm}.docx", DOCX_MT, key="h_docx")
        d2.download_button("Download Markdown", rep, f"{nm}.md", "text/markdown", key="h_md")
        st.divider()
        st.markdown(rep)


def api_key():
    return (os.getenv("ANTHROPIC_API_KEY") or "").strip().strip("\"'")


def call_claude(system, content, ph, live, effort=None):
    cl = claude_client.make_client(api_key())
    buf, n = "", 0
    with cl.messages.stream(model=MODEL, max_tokens=MAX_OUT, system=system,
                            extra_body={"output_config": {"effort": effort or EFFORT}},
                            messages=[{"role": "user", "content": content}]) as s:
        for t in s.text_stream:
            buf += t
            n += 1
            if n % 40 == 0:
                if live:
                    ph.markdown(buf)
                else:
                    ph.caption(f"Working... {len(buf):,} characters written")
        final = s.get_final_message()
    return buf, final.stop_reason


def save_history(report, docx_bytes, product, client_name, audit_date, files, engine_stamp=None):
    d = db()
    if not d:
        return
    row = {"username": st.session_state["user"], "client": client_name, "product": product,
           "audit_date": audit_date.isoformat(), "files": ", ".join(getattr(f, "name", f) for f in files), "report": report}
    stamp = engine_stamp if engine_stamp is not None else st.session_state.get("engine_stamp", "")
    if stamp:
        row["engine_stamp"] = str(stamp)
    try:
        if docx_bytes:
            path = f"{st.session_state['user']}/{datetime.datetime.now():%Y%m%d_%H%M%S}.docx"
            d.storage.from_("reports").upload(path, docx_bytes, {"content-type": DOCX_MT})
            row["docx_path"] = path
    except Exception:
        row.pop("docx_path", None)
    last = None
    for _ in range(3):  # retry without optional columns the table may not have yet
        try:
            d.table("audits").insert(row).execute()
            st.success("Report saved to History.")
            return
        except Exception as e:
            last = e
            removed = False
            for k in ("engine_stamp", "docx_path"):
                if k in row:
                    row.pop(k)
                    removed = True
                    break
            if not removed:
                break
    st.warning(f"Report could not be saved to History: {last}")


def file_blocks(blobs):
    out = []
    for name, raw in blobs:
        data = base64.standard_b64encode(raw).decode()
        if name.lower().endswith(".pdf"):
            out.append({"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": data}})
        else:
            mt = {"png": "image/png", "webp": "image/webp"}.get(name.lower().rsplit(".", 1)[-1], "image/jpeg")
            out.append({"type": "image", "source": {"type": "base64", "media_type": mt, "data": data}})
    return out


def grid_blocks(pdf_path):
    try:
        imgs = labelart.grid_images(pdf_path)
    except Exception:
        return []
    out = []
    for i, raw in enumerate(imgs, 1):
        out.append({"type": "text", "text": (f"Grid view of artwork page {i}, for reading positions: thin lines every 5 percent; the numbers "
                                              "on the top edge are percent of the page width and on the left edge percent of the page height.")})
        out.append({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.standard_b64encode(raw).decode()}})
    return out


def create_label(skill_text, data, meta, blobs, pdf, work):
    dbg = {"raw": "", "edits": None, "notes": None, "error": ""}
    st.session_state["label_debug"] = dbg
    try:
        content = file_blocks(blobs) + list(st.session_state.get("extra_blocks", [])) + grid_blocks(pdf)
        content.append({"type": "text", "text": (
            f"{meta.get('pmap', '')}FINAL AUDIT REPORT:\n{data if isinstance(data, str) else json.dumps(data, ensure_ascii=False)}\n\n"
            "Prepare the corrected label artwork edits as described.")})
        system = [{"type": "text", "text": WRAPPER_LABEL},
                  {"type": "text", "text": skill_text, "cache_control": {"type": "ephemeral"}}]
        ph = st.empty()
        buf, _ = call_claude(system, content, ph, live=False, effort=LABEL_EFFORT)
        ph.empty()
        dbg["raw"] = buf[:20000]
        ldata, _ = parse_answer(buf)
        edits = labelart.clean_edits(ldata.get("edits"))
        notes = [str(n) for n in ldata.get("notes", [])]
        dbg["edits"], dbg["notes"] = edits, notes
        if not edits:
            raise ValueError("The model returned no usable edits for the artwork.")
        final, blue = os.path.join(work, "final.pdf"), os.path.join(work, "final_blue.pdf")
        placed, n_a = labelart.build_label(pdf, edits, final, blue=False)
        labelart.build_label(pdf, edits, blue, blue=True)
        return {"pdf": open(final, "rb").read(), "pdf_blue": open(blue, "rb").read(),
                "png": labelart.render_pngs(final), "png_blue": labelart.render_pngs(blue),
                "notes": notes + n_a, "count": len(edits), "placed": placed}
    except Exception:
        import traceback
        dbg["error"] = traceback.format_exc()[-3000:]
        raise


def parse_answer(buf):
    """Returns (data, warning). Raises if nothing usable."""
    try:
        return fullreport.parse_json(buf), ""
    except Exception:
        pass
    data = fullreport.repair_json(buf)
    return data, ("The model's answer was cut off at the output limit. The report holds everything that was complete; "
                  "later parts (for example the last findings or the suggested label) may be missing. "
                  "Run it again with AUDIT_EFFORT set to high for a complete one.")


def finish_full(data, warn, pdf, work, meta, blobs, label, skill_text=None, with_label=False):
    st.session_state.pop("label", None)
    st.session_state.pop("label_error", None)
    revnote = str(data.pop("reviser_note", "") or "")
    info = {"note": ""}

    def post(dd):
        if db():
            try:
                info["note"] = libcheck.verify(db(), dd, api_key())
            except Exception as e:
                info["note"] = f"Library check could not run: {e}"

    with st.spinner("Checking the library, marking the artwork and building the Word report..."):
        out, marked, d = fullreport.finalize(data, pdf, SKILL_DIR, work, meta["product"], meta["client"], meta["date_str"], post=post)
    plain = open(out, "rb").read()
    lab = None
    if with_label and skill_text:
        try:
            with st.spinner("Creating the final label artwork..."):
                lab = create_label(skill_text, data, meta, blobs, pdf, work)
            labelart.append_to_docx(out, lab["png"], lab["png_blue"])
        except Exception as e:
            lab = None
            st.session_state["label_error"] = f"The report is ready, but the final label could not be created: {e}"
    docx_bytes = open(out, "rb").read()
    if lab:
        st.session_state["label"] = lab
    st.session_state["pdf"] = open(pdf, "rb").read()
    st.session_state["full"] = {
        "name": re.sub(r"[^A-Za-z0-9_-]+", "_", meta["product"] or "label") + "_Label_Audit_Report",
        "docx": docx_bytes, "docx_plain": plain, "marked": [open(m, "rb").read() for m in marked], "data": data,
        "rows": [{"Sr.": f["n"], "Severity": f["sev"], "Page": f["page"], "As printed": f["printed"],
                  "Deficiency": f["deficiency"], "Provision": f["prov"], "Correction": f["fix"],
                  "Library": f.get("lib_status", ""), "Box": f["box_source"]} for f in d["findings"]],
        "executive": d["executive"], "libnote": info["note"], "warn": warn, "revnote": revnote,
        "engine": st.session_state.get("engine_stamp", "")}
    save_history(fullreport.summary_markdown(d), docx_bytes, label, meta["client"], meta["date"], [n for n, _ in blobs])


REVISE_FULL = ("The current report is the JSON object below. Apply ONLY the change the user asks for, and return the COMPLETE "
               "updated JSON object in the same schema. Leave every other field as it is; if findings are removed or added, "
               "renumber nothing yourself (the app numbers them) and keep the order. Look at the label before you agree to a change: "
               "if the user says a finding is wrong but the label shows the defect, keep it. If the user supplies a fact "
               "(for example a figure from the formulation sheet), use it and say so. Add one extra key \"reviser_note\": a "
               "short plain statement of what you changed, and what you did not change and why. Keep the JSON compact.")


def doc_blocks(docs):
    """Case documents (from ingest) as content for the model: text as text, PDF and images as they are."""
    out = []
    for d in docs:
        if "text" in d:
            out.append({"type": "text", "text": f"CASE DOCUMENT {d['name']}:\n{d['text']}"})
        else:
            out += file_blocks([(d["name"], d["raw"])])
    return out


def _table_md(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    for r in rows:
        out.append("| " + " | ".join(str(c).replace("|", "/").replace("\n", " ") for c in r) + " |")
    return "\n".join(out)


def review_markdown(spec, meta):
    cr, lab = spec.get("case_review") or {}, spec.get("label") or {}
    L = [f"# Case review and new label: {meta.get('product') or 'product'}", "",
         f"Client: {meta.get('client') or '-'}  |  Date {meta.get('date_str')}", "", "## Summary", str(cr.get("summary", "")), ""]
    cf = [[x.get("ingredient", ""), x.get("issue", ""), x.get("provision", ""), x.get("action", "")] for x in cr.get("composition_findings") or [] if isinstance(x, dict)]
    if cf:
        L += ["## Composition findings", _table_md(["Ingredient", "Issue", "Provision", "Action"], cf), ""]
    if cr.get("daily_dose"):
        L += ["## Daily dose", str(cr["daily_dose"]), ""]
    cd = [[x.get("claim", ""), x.get("decision", ""), x.get("reason", "")] for x in cr.get("claims_decisions") or [] if isinstance(x, dict)]
    if cd:
        L += ["## Claims", _table_md(["Proposed claim", "Decision", "Reason"], cd), ""]
    if cr.get("assumptions"):
        L += ["## Assumptions"] + [f"- {a}" for a in cr["assumptions"]] + [""]
    if cr.get("open_points"):
        L += ["## Open points for the client"] + [f"- {a}" for a in cr["open_points"]] + [""]
    L += ["## What the label says",
          f"- Brand: {lab.get('brand', '')}", f"- Category: {lab.get('category', '')}", f"- Name: {lab.get('descriptor', '')}",
          f"- Target group: {lab.get('target_group', '')}", f"- Veg / non-veg mark: {lab.get('veg', '')}",
          f"- Net quantity: {lab.get('net_quantity', '')}"]
    L += [f"- Claim: {c}" for c in lab.get("claims") or []]
    L += [f"- Ingredients: {lab.get('ingredients', '')}"] + [f"- Statement: {x}" for x in lab.get("statements") or []]
    return "\n".join(L)


def finish_newlabel(spec, meta, names, case_text, warn):
    lab = spec.get("label") or {}
    pdf_bytes, warns = labelgen.render(lab)
    pngs = labelgen.to_pngs(pdf_bytes)
    md = review_markdown(spec, meta)
    try:
        dp = os.path.join(tempfile.mkdtemp(), "case.docx")
        open(dp, "wb").write(md_to_docx(md))
        labelart.append_images(dp, "New label artwork", pngs,
                               "The label built from the case details. Square brackets are figures or details the client still has to give. "
                               "The FSSAI logo, QR code and barcode are placeholders. The designer checks type sizes and layout before print.")
        docx_bytes = open(dp, "rb").read()
    except Exception:
        docx_bytes = md_to_docx(md)
    st.session_state["newlabel"] = {
        "spec": spec, "pdf": pdf_bytes, "png": pngs, "docx": docx_bytes, "md": md, "warnings": warns, "warn": warn,
        "name": re.sub(r"[^A-Za-z0-9_-]+", "_", meta.get("product") or "label") + "_New_Label",
        "case_text": case_text, "rows": spec.get("case_review", {}).get("composition_findings") or [],
        "engine": st.session_state.get("engine_stamp", "")}
    st.session_state["blobs"], st.session_state["meta"], st.session_state["names"] = [], meta, names
    save_history(md, docx_bytes, (meta.get("product") or "label") + " (new label)", meta.get("client"), meta.get("date"), names)


def execute_new_label(blocks, case_text, meta, skill_text, names=()):
    content = list(blocks)
    st.session_state["extra_blocks"] = list(blocks)
    content.append({"type": "text", "text": (
        f"Client: {meta['client'] or 'not given'}\nProduct: {meta['product'] or 'not given'}\nDate: {meta['date_str']}\n\n"
        f"CASE DETAILS (pasted by the user):\n{case_text or 'none'}\n\nBuild the case review and the label specification as described.")})
    system = [{"type": "text", "text": WRAPPER_NEWLABEL}, {"type": "text", "text": skill_text, "cache_control": {"type": "ephemeral"}}]
    ph = st.empty()
    try:
        with st.spinner("Reading the case and building the label. This can take 3 to 8 minutes."):
            buf, stop = call_claude(system, content, ph, live=False)
        ph.empty()
        try:
            spec, warn = parse_answer(buf)
        except Exception:
            with st.expander("Raw model output"):
                st.code(buf[:20000])
            st.error("The model's answer could not be read" + (" (it hit the output limit)." if stop == "max_tokens" else ".") + " Please run it again.")
            return
        finish_newlabel(spec, meta, list(names), case_text, warn)
    except anthropic.APIError as e:
        st.error(f"API error: {e}")
    except Exception as e:
        st.error(f"Could not build the label: {e}")


def execute_audit(blobs, meta, listing, notes, make_label, skill_text, extra_blocks=None):
    """Every audit gives the full report: marked artwork, deficiency schedule and Word report."""
    work = tempfile.mkdtemp()
    pdf = os.path.join(work, "artwork.pdf")
    try:
        content = file_blocks(blobs) + list(extra_blocks or [])
        pmap = fullreport.build_artwork(blobs, pdf)
        pmap_text = ("Artwork pages in order (page numbers for the findings):\n" +
                     "\n".join(f"Page {i}: {t}" for i, t in enumerate(pmap, 1)) + "\n\n")
        meta["pmap"] = pmap_text
        content += grid_blocks(pdf)
    except Exception as e:
        st.error(f"Could not read the uploaded files: {e}")
        return
    content.append({"type": "text", "text": (
        f"Audit this label.\nClient: {meta['client'] or 'not given'}\nProduct: {meta['product'] or 'not given'}\n"
        f"Audit date: {meta['date_str']}\n{pmap_text}"
        f"Online listing text:\n{listing or 'none supplied'}\n\nNotes:\n{notes or 'none'}\n\n"
        "Run Steps 1 to 4 of the skill fully and return the JSON object described in the environment overrides.")})
    system = [{"type": "text", "text": WRAPPER_FULL},
              {"type": "text", "text": skill_text, "cache_control": {"type": "ephemeral"}}]
    ph = st.empty()
    try:
        with st.spinner("Audit in progress. This can take 3 to 10 minutes."):
            buf, stop = call_claude(system, content, ph, live=False)
        ph.empty()
        st.session_state["blobs"], st.session_state["meta"] = blobs, meta
        st.session_state["extra_blocks"] = list(extra_blocks or [])
        st.session_state["pdf"] = open(pdf, "rb").read()
        try:
            data, warn = parse_answer(buf)
        except Exception:
            with st.expander("Raw model output"):
                st.code(buf[:20000])
            st.error("The model's answer was not valid JSON" + (" (it hit the output limit)." if stop == "max_tokens" else ".")
                     + " Run the audit again, or set AUDIT_EFFORT to high.")
            return
        finish_full(data, warn, pdf, work, meta, blobs, meta["product"], skill_text=skill_text, with_label=make_label)
    except anthropic.APIError as e:
        st.error(f"API error: {e}")
    except Exception as e:
        st.error(f"Could not build the report: {e}")


def render_label(skill_text):
    full = st.session_state.get("full")
    if not full:
        return
    if not st.session_state.get("pdf"):
        st.info("The artwork of this audit is no longer in memory. Run the audit again to create the label.")
        return
    return _render_label(skill_text, full["data"], full["name"], full)


def _render_label(skill_text, data, name, r):
    st.caption("Puts the corrected wording into your original artwork: text, tables and the veg mark. Logos, seals, QR codes and "
               "photographs are not redrawn. The notes say what a designer must do by hand.")
    if st.button("Create final label artwork" if not st.session_state.get("label") else "Create it again", key="mk_label"):
        if not api_key():
            st.error("ANTHROPIC_API_KEY is not set.")
            return
        meta, blobs = st.session_state["meta"], st.session_state["blobs"]
        work = tempfile.mkdtemp()
        pdf = os.path.join(work, "artwork.pdf")
        open(pdf, "wb").write(st.session_state["pdf"])
        try:
            with st.spinner("Creating the final label artwork..."):
                lab = create_label(skill_text, data, meta, blobs, pdf, work)
            st.session_state["label"] = lab
            st.session_state.pop("label_error", None)
            if r:
                try:  # the Word report gets the label pages too
                    dp = os.path.join(work, "report_label.docx")
                    open(dp, "wb").write(r.get("docx_plain") or r["docx"])
                    labelart.append_to_docx(dp, lab["png"], lab["png_blue"])
                    st.session_state["full"]["docx"] = open(dp, "rb").read()
                except Exception:
                    pass
            st.rerun()
        except anthropic.APIError as e:
            st.error(f"API error: {e}")
        except Exception as e:
            st.error(f"Could not create the final label: {e}")
    lab = st.session_state.get("label")
    if lab:
        t1, t2 = st.tabs(["Final label", "Changes in blue"])
        with t1:
            for i, img in enumerate(lab["png"], 1):
                st.image(img, caption=f"Page {i}")
            st.download_button("Download final label (PDF)", lab["pdf"], f"{name}_final_label.pdf", "application/pdf", key="dl_lab")
        with t2:
            for i, img in enumerate(lab["png_blue"], 1):
                st.image(img, caption=f"Page {i}")
            st.download_button("Download with changes in blue (PDF)", lab["pdf_blue"], f"{name}_final_label_blue.pdf", "application/pdf", key="dl_lab_b")
        if lab["placed"] == 0:
            st.warning("None of the changes could be placed on the artwork itself. The last page of the label lists the corrected wording "
                       "place by place, so a designer can apply it. A designer's original PDF places changes much better than a photo.")
        st.caption(f"{lab['placed']} of {lab['count']} changes placed on the artwork. The last page lists every change. "
                   "Check the label before it goes to print.")
        if lab["notes"]:
            with st.expander(f"Notes for the designer ({len(lab['notes'])})"):
                for n in lab["notes"]:
                    st.write("- " + n)
    dbg = st.session_state.get("label_debug")
    if dbg and st.session_state.get("role") == "admin":
        with st.expander("Label details (for the admin)"):
            st.write(f"Edits returned by the model: {len(dbg['edits']) if dbg['edits'] is not None else 'none'}")
            if dbg["error"]:
                st.code(dbg["error"])
            if dbg["edits"]:
                st.json(dbg["edits"])
            if dbg["raw"]:
                st.caption("Model answer (first part):")
                st.code(dbg["raw"][:6000], language="json")


def render_revise(skill_text):
    full, newl = st.session_state.get("full"), st.session_state.get("newlabel")
    if not (full or newl) or not (newl or st.session_state.get("blobs")):
        return
    st.divider()
    st.markdown("**Ask for changes**")
    st.caption("Tell the app what to correct, the way you would tell a colleague. It changes only that and rebuilds the report.")
    with st.form("revise", clear_on_submit=True):
        instr = st.text_area("What should be changed?", height=100,
                             placeholder="For example: make finding 3 Minor. Remove finding 7, the veg mark is correct. "
                                         "Add a finding for the missing batch number. Shorten the executive position.")
        go_ = st.form_submit_button("Apply changes", type="primary")
    if not go_ or not instr.strip():
        return
    if not api_key():
        st.error("ANTHROPIC_API_KEY is not set.")
        return
    meta, blobs = st.session_state["meta"], st.session_state["blobs"]
    content, ph = file_blocks(blobs) + list(st.session_state.get("extra_blocks", [])), st.empty()
    try:
        if newl:
            content = list(st.session_state.get("extra_blocks", []))
            content.append({"type": "text", "text": (
                "The current case review and label specification are the JSON object below. Apply ONLY the change the user asks for and "
                "return the COMPLETE updated JSON object in the same schema. Leave everything else as it is. Keep every rule of the label: "
                "never invent figures, and do not put back a claim the checklist does not allow; if the user asks for that, keep it out and "
                "say why in case_review.open_points.\n\n"
                f"CASE DETAILS:\n{newl.get('case_text') or 'none'}\n\nCURRENT JSON:\n{json.dumps(newl['spec'], ensure_ascii=False)}\n\n"
                f"CHANGE REQUESTED BY THE USER:\n{instr.strip()}")})
            system = [{"type": "text", "text": WRAPPER_NEWLABEL},
                      {"type": "text", "text": skill_text, "cache_control": {"type": "ephemeral"}}]
            with st.spinner("Applying your changes..."):
                buf, stop = call_claude(system, content, ph, live=False, effort=REVISE_EFFORT)
            ph.empty()
            try:
                spec, warn = parse_answer(buf)
            except Exception:
                st.error("The revised answer could not be read. Nothing was changed. Try again, or word the change more simply.")
                return
            finish_newlabel(spec, meta, st.session_state.get("names", []), newl.get("case_text", ""), warn)
        elif full:
            content.append({"type": "text", "text": (
                f"{REVISE_FULL}\n\nCURRENT REPORT JSON:\n{json.dumps(full['data'], ensure_ascii=False)}\n\n"
                f"CHANGE REQUESTED BY THE USER:\n{instr.strip()}")})
            system = [{"type": "text", "text": WRAPPER_FULL},
                      {"type": "text", "text": skill_text, "cache_control": {"type": "ephemeral"}}]
            with st.spinner("Applying your changes..."):
                buf, stop = call_claude(system, content, ph, live=False, effort=REVISE_EFFORT)
            ph.empty()
            try:
                data, warn = parse_answer(buf)
            except Exception:
                st.error("The revised answer could not be read. Nothing was changed. Try again, or word the change more simply.")
                return
            work = tempfile.mkdtemp()
            pdf = os.path.join(work, "artwork.pdf")
            open(pdf, "wb").write(st.session_state["pdf"])
            finish_full(data, warn, pdf, work, meta, blobs, (meta["product"] or "label") + " (revised)",
                        skill_text=skill_text, with_label=bool(st.session_state.get("label")))
        st.rerun()
    except anthropic.APIError as e:
        st.error(f"API error: {e}")
    except Exception as e:
        st.error(f"Could not apply the change: {e}")


def page_audit(skill_text, est_tokens):
    if not skill_text.strip():
        st.error("The skills/fssai-label-audit folder is empty. Place the skill files in it.")
        return
    with st.container(key="audit_card"):
        st.markdown('<div class="card-head"><h3><span class="num">01</span> Audit brief</h3>'
                    '<span class="meta">ENGINE-STAMPED REPORT</span></div>', unsafe_allow_html=True)
        product = st.text_input("Product name", placeholder="Product name, for example Vitalmax Joint Care Capsules")
        no_label = st.checkbox("No label yet: create the label from the case details", key="no_label")
        if no_label:
            case_text = st.text_area("Case details", height=170, key="case_text",
                                     placeholder="Paste what the client sent: product and brand, composition per tablet or capsule, dose, "
                                                 "claims they want, pack size, price, manufacturer and marketer with licence numbers, colours.")
            files = st.file_uploader("Case documents (optional): the client's brief, formulation sheet, emails, photos. Any file type.",
                                     type=None, accept_multiple_files=True)
            doc_names = set()
        else:
            case_text = ""
            files = st.file_uploader("Add the label panels (PDF or images) and, if you have them, case documents such as the formulation "
                                     "sheet or the client's e-mail. Any file type: Word, Excel, PowerPoint, text, e-mail, ZIP and more.",
                                     type=None, accept_multiple_files=True)
            doc_names = set()
            art_like = [(i, f) for i, f in enumerate(files or []) if f.name.lower().endswith(tuple(ingest.IMG_EXT) + (".pdf", ".svg", ".ai", ".eps", ".xps", ".oxps"))]
            if art_like:
                with st.expander("What is each file? PDFs and pictures are taken as the label unless you say otherwise"):
                    for i, f in art_like:
                        if st.selectbox(f.name, ["Label artwork", "Case document"], key=f"role_{i}_{f.name}") == "Case document":
                            doc_names.add(f.name)
        if no_label is False and not files:
            st.caption("Can be read: " + ingest.SUPPORTED + ".")
        with st.expander("More details (optional)"):
            c1, c2 = st.columns(2)
            client_name = c1.text_input("Client / case")
            audit_date = c2.date_input("Audit date", datetime.date.today())
            listing = st.text_area("Online listing text: title, description, price, seller details", height=110)
            notes = st.text_area("Extra notes: usage, formulation sheet figures, anything known", height=80)
        if no_label:
            make_label = True
            b1, b2, b3 = st.columns([3, 2, 1.6])
            b1.caption("The app reads the case, checks the composition and the claims, and draws a compliant label.")
        else:
            make_label = st.checkbox("Also create the final label artwork (the corrected label, added to the Word report)", value=True)
            b1, b2, b3 = st.columns([3, 2, 1.6])
            b1.caption("Every audit gives the full report: marked artwork, deficiency schedule, Word report and corrected label.")
        b2.markdown(f'<div class="badge">{model_label()}</div>', unsafe_allow_html=True)
        can_run = bool(files or case_text.strip()) if no_label else bool(files)
        run = b3.button("Create label" if no_label else "Run audit", type="primary", disabled=not can_run, width="stretch")

    if run:
        if sum(f.size for f in files) > MAX_UPLOAD_MB * 1024 * 1024:
            st.error(f"Keep the total upload under {MAX_UPLOAD_MB} MB.")
            return
        if est_tokens > MAX_CTX:
            st.error("The skill files exceed the context limit. The admin must set EXCLUDE_FILES.")
            return
        if not api_key():
            st.error("ANTHROPIC_API_KEY is not set.")
            return
        for k in ("full", "blobs", "meta", "pdf", "label", "label_error", "label_debug", "newlabel"):
            st.session_state.pop(k, None)
        blobs = [(f.name, f.getvalue()) for f in files]
        meta = {"product": product, "client": client_name, "date": audit_date, "date_str": audit_date.strftime("%d.%m.%Y")}
        if no_label:
            art, docs, inotes, emb = ingest.ingest(blobs, all_docs=True)
            for n in inotes:
                st.warning(n)
            blocks = doc_blocks(docs) + (file_blocks(emb[:6]) if emb else [])
            text = "\n\n".join(x for x in (case_text, notes, listing and "ONLINE LISTING TEXT:\n" + listing) if x)
            if not blocks and not text.strip():
                st.error("Nothing could be read. Paste the case details or upload a readable file.")
                return
            execute_new_label(blocks, text, meta, skill_text, names=[n for n, _ in blobs])
        else:
            art, docs, inotes, emb = ingest.ingest(blobs, doc_names=doc_names)
            for n in inotes:
                st.warning(n)
            if not art and emb:
                art = emb[:6]
                st.info("No separate label file was uploaded, so the pictures found inside the Word or PowerPoint file were used as the label.")
            if not art:
                st.error("No label artwork was found. Upload the label as PDF or pictures, or tick 'No label yet' to create the label from the case details.")
                return
            execute_audit(art, meta, listing, notes, make_label, skill_text, extra_blocks=doc_blocks(docs))

    nl = st.session_state.get("newlabel")
    if nl:
        st.download_button("Download Word report", nl["docx"], f"{nl['name']}.docx", DOCX_MT, type="primary")
        if nl.get("engine"):
            st.caption(f"Engine version stamp: {nl['engine']}")
        if nl.get("warn"):
            st.warning(nl["warn"])
        t_cr, t_lb = st.tabs(["Case review", "New label"])
        with t_cr:
            st.markdown(nl["md"])
        with t_lb:
            for i, img in enumerate(nl["png"], 1):
                st.image(img, caption=f"Label, page {i}")
            st.download_button("Download label (PDF)", nl["pdf"], f"{nl['name']}.pdf", "application/pdf", key="dl_newlabel")
            if nl["warnings"]:
                with st.expander(f"Notes for the designer ({len(nl['warnings'])})"):
                    for w in nl["warnings"]:
                        st.write("- " + w)
        render_revise(skill_text)
        return
    full_r = st.session_state.get("full")
    if full_r and st.session_state.get("label_error"):
        st.warning(st.session_state["label_error"])
    if full_r:
        r = full_r
        st.download_button("Download Word report", r["docx"], f"{r['name']}.docx", DOCX_MT, type="primary")
        if r.get("warn"):
            st.warning(r["warn"])
        if r.get("revnote"):
            st.info("About the last change: " + r["revnote"])
        t_rep, t_mark, t_lab = st.tabs(["Report", "Marked artwork", "Final label"])
        with t_rep:
            st.markdown("**Executive position**")
            st.write(r["executive"])
            st.markdown("**Deficiency schedule**")
            st.caption(r.get("libnote") or "Library check not run (no library loaded).")
            if r.get("engine"):
                st.caption(f"Engine version stamp: {r['engine']}")
            st.dataframe(r["rows"], width="stretch")
            st.caption("Box: text = found on the label; estimate = placed from the model's estimate, check it in the Word report.")
        with t_mark:
            for i, img in enumerate(r["marked"], 1):
                st.image(img, caption=f"Artwork page {i}")
        with t_lab:
            render_label(skill_text)
    render_revise(skill_text)


# ------------------------------------------------------------------ project home
@st.cache_data(ttl=90)
def panel_stats():
    out, sb = {}, db()
    if not sb:
        return out
    try:
        f = sb.table("library_files").select("pages").execute().data
        out["lib_files"], out["lib_pages"] = len(f), sum(x["pages"] or 0 for x in f)
    except Exception:
        pass
    try:
        out["sheets"] = len(sb.table("ledger_sheets").select("sheet").execute().data)
        out["rows"] = sb.table("ledger_rows").select("sheet", count="exact").limit(1).execute().count or 0
    except Exception:
        pass
    try:
        r = sb.table("scan_seen").select("first_seen").order("first_seen", desc=True).limit(1).execute().data
        out["scan"] = r[0]["first_seen"] if r else None
        out["pending"] = len(sb.table("updates_inbox").select("id").in_("status", ["pending", "needs_pdf"]).execute().data)
    except Exception:
        pass
    return out


def go(menu, open_id=None):
    st.session_state["menu"] = menu
    if open_id is not None:
        st.session_state["open_id"] = open_id


def render_recents(user, role):
    if not db():
        return
    try:
        q = db().table("audits").select("id,created_at,product,client,username").order("created_at", desc=True).limit(8)
        if role != "admin":
            q = q.eq("username", user)
        rows = q.execute().data
    except Exception:
        return
    hc1, hc2 = st.columns([4, 1], vertical_alignment="bottom")
    hc1.markdown('<div class="section-head"><div><h3>Recent audits</h3>'
                 '<p>Latest reviews saved in this workspace.</p></div></div>', unsafe_allow_html=True)
    hc2.button("View all", key="rec_all", width="stretch", on_click=go, args=("History",))
    if not rows:
        st.caption("No audits yet. Your audits will appear here.")
        return
    try:
        box = st.container(key="recents")
    except TypeError:
        box = st.container()
    with box:
        for r in rows:
            c1, c2 = st.columns([6, 1.6])
            c1.button((r["product"] or "Untitled audit") + (f"  /  {r['client']}" if r.get("client") else ""),
                      key=f"rc{r['id']}", width="stretch", on_click=go, args=("History", r["id"]))
            c2.markdown(f'<div class="ago">{ago(r["created_at"])}</div>', unsafe_allow_html=True)


def render_panel(role, sizes, est_tokens, stamp=""):
    stt = panel_stats()
    pct = max(2, min(100, int(est_tokens / max(1, MAX_CTX) * 100)))
    stamp_main = f"#{stamp}" if stamp else "Local"
    stamp_sub = "published engine" if stamp else "repository copy"
    engine = f"""
<div class="rcard">
  <div class="rcard-head"><div class="rcard-title"><svg viewBox="0 0 24 24" fill="none"><path d="M6 4h9l4 4v12H6z" stroke="currentColor" stroke-width="1.6"/><path d="M15 4v4h4M9 12h7M9 15.5h5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>Engine</div></div>
  <div class="big">{stamp_main} <small>· {stamp_sub}</small></div>
  <div class="sub">{len(sizes)} engine files, about {est_tokens // 1000}k tokens. Running from the published version.</div>
  <div class="bar"><i style="width:{pct}%"></i></div>
</div>
"""
    if stt.get("lib_files") is not None:
        lib_body = (f'<div class="kv"><span>Documents</span><b>{stt["lib_files"]:,} PDFs</b></div>'
                    f'<div class="kv"><span>Pages indexed</span><b>{stt.get("lib_pages", 0):,}</b></div>')
    else:
        lib_body = '<div class="kv"><span>Library</span><b>Not loaded</b></div>'
    library = f"""
<div class="rcard">
  <div class="rcard-head"><div class="rcard-title"><svg viewBox="0 0 24 24" fill="none"><path d="M4 7c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3Zm0 0v10c0 1.7 3.6 3 8 3s8-1.3 8-3V7" stroke="currentColor" stroke-width="1.6"/></svg>Regulation library</div></div>
  {lib_body}
</div>
"""
    if stt.get("rows"):
        ledger_body = (f'<div class="kv"><span>Checklist</span><b>{stt["rows"]:,} rows</b></div>'
                       f'<div class="kv"><span>Sheets</span><b>{stt.get("sheets", 0)}</b></div>')
    else:
        ledger_body = '<div class="kv"><span>Ledger</span><b>Not loaded</b></div>'
    ledger = f"""
<div class="rcard">
  <div class="rcard-head"><div class="rcard-title"><svg viewBox="0 0 24 24" fill="none"><path d="M4 5h16v14H4zM4 10h16M10 10v9" stroke="currentColor" stroke-width="1.6"/></svg>Control ledger</div></div>
  {ledger_body}
</div>
"""
    can_manage = role == "admin" and db()
    show_inbox = can_manage
    last = ago(stt["scan"]) if stt.get("scan") else "not run yet"
    pending = f'<div class="kv" style="margin-top:8px;border-top:1px solid #efebe1;padding-top:8px"><span>Waiting for review</span><b>{stt["pending"]} items</b></div>' if stt.get("pending") else ""
    scan = f"""
<div class="rcard{' scan' if show_inbox else ''}">
  <div class="rcard-head"><div class="rcard-title"><svg viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="8.5" stroke="currentColor" stroke-width="1.6"/><path d="M12 7.5V12l3 2" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>Weekly scan</div></div>
  <div class="sub" style="margin-top:0">FSSAI amendment scan, last run {last}.</div>
  {pending}
</div>
"""
    with st.container(key="rail"):
        with st.container(key="rail_engine"):
            st.markdown(engine, unsafe_allow_html=True)
            if can_manage:
                st.button("Manage", key="p_man", on_click=go, args=("Updates and ledger",))
        st.markdown(library + ledger, unsafe_allow_html=True)
        with st.container(key="rail_scan"):
            st.markdown(scan, unsafe_allow_html=True)
            if show_inbox:
                st.button("Open inbox", key="p_inb", on_click=go, args=("Updates and ledger",))


# ------------------------------------------------------------------ main
def main():
    st.set_page_config(page_title="FSSAI Label Audit", layout="wide")
    st.html(CSS)
    if not st.session_state.get("splash_done"):
        splash()
        return
    if not login():
        return
    if st.session_state.pop("just_unlocked", False):
        st.markdown(ui_theme.GRANT_HTML, unsafe_allow_html=True)
        _parent_js(ui_theme.GRANT_JS)
    user, role = st.session_state["user"], st.session_state["role"]
    d = db()
    stamp = ""
    if d is not None:
        try:
            stamp = updates.skill_stamp(d)
        except Exception as e:
            st.error("The published audit rules could not be loaded from the database. Auditing is stopped so "
                     "that an old version of the rules is not used. Please retry; if it keeps failing, check "
                     "the Supabase connection.")
            st.caption(str(e))
            if st.button("Retry loading rules"):
                st.cache_resource.clear()
                st.rerun()
            st.stop()
    try:
        skill_text, sizes = load_skill(stamp)
    except Exception as e:
        st.error("The published audit rules could not be loaded from the database. Auditing is stopped so that "
                 "an old version of the rules is not used. Please retry; if it keeps failing, check the "
                 "Supabase connection.")
        st.caption(str(e))
        if st.button("Retry loading rules"):
            st.cache_resource.clear()
            st.rerun()
        st.stop()
    st.session_state["engine_stamp"] = stamp
    est_tokens = int(len(skill_text) / 3.2)
    pages = ["New audit"]
    if db():
        pages.append("History")
        if role == "admin":
            pages.append("Updates and ledger")
            pages.append("Users")
    if st.session_state.get("menu") not in pages:
        st.session_state["menu"] = "New audit"

    show_about = False
    with st.sidebar:
        st.markdown(ui_theme.sidebar_brand_html(), unsafe_allow_html=True)
        page = st.radio("Menu", pages, key="menu", label_visibility="collapsed")
        st.markdown('<div class="side-cap" style="margin-top:8px">Practice</div>', unsafe_allow_html=True)
        if st.button("About the practice", key="nav_about", width="stretch"):
            show_about = True
        st.markdown(ui_theme.sidebar_bottom_html(user, role, stamp, len(sizes)), unsafe_allow_html=True)
        if st.button("Logout", key="logout", width="stretch"):
            st.session_state.clear()
            st.session_state["splash_done"] = True
            st.rerun()
        if role == "admin":
            with st.expander("Admin"):
                for n, c in sizes:
                    st.caption(f"{n}: {c:,} chars")
                st.caption(f"Approx tokens: {est_tokens:,} (limit {MAX_CTX:,})")
                st.caption(f"Model: {MODEL} | effort: {EFFORT}")
                st.caption("History and users: " + ("on" if db() else "off (Supabase not configured)"))
                if db():
                    st.caption("Library loaded: " + ("yes" if libcheck.library_ready(db()) else "no"))
                if st.button("Test API key"):
                    k = os.getenv("ANTHROPIC_API_KEY") or ""
                    if not k:
                        st.error("ANTHROPIC_API_KEY is not set in the app settings.")
                    else:
                        st.caption(f"Key seen by the app: {k[:7]}...{k[-4:]}  | length {len(k)} | "
                                   f"starts with sk-ant-: {k.startswith('sk-ant-')} | has spaces or quotes: "
                                   f"{k != k.strip() or chr(34) in k or chr(39) in k or ' ' in k}")
                        try:
                            claude_client.make_client(k.strip()).messages.create(
                                model="claude-haiku-5-5", max_tokens=5, messages=[{"role": "user", "content": "Say OK"}])
                            st.success("The key works.")
                        except Exception as e:
                            st.error(f"The key was refused: {e}")
                if est_tokens > MAX_CTX:
                    st.error("The skill files are too large. Add some files to EXCLUDE_FILES.")

    initials = (re.sub(r"[^A-Za-z0-9]", "", user or "")[:2] or "U").upper()
    title_txt = " ".join(w if w.lower() == "fssai" else w.capitalize() for w in APP_TITLE.split())
    with st.container(key="topbar"):
        c1, c2, c3 = st.columns([8, 1.4, 0.55], vertical_alignment="center")
        c1.markdown(f'<div class="topbar-crumb">Workspace <span class="dot-sep">/</span> '
                    f'<b>{html.escape(title_txt)}</b></div>', unsafe_allow_html=True)
        with c2:
            if st.button("About firm", key="about_top"):
                show_about = True
        c3.markdown(f'<div class="top-avatar">{initials}</div>', unsafe_allow_html=True)

    if page == "History":
        page_history()
    elif page == "Users":
        page_users()
    elif page == "Updates and ledger":
        stt = panel_stats()
        page_head("Rule control room", "Updates &amp; <em>ledger.</em>",
                  "Nothing reaches the library, ledger or engine files until it is approved here. "
                  "Proposals submitted from Cowork wait for an administrator's decision.",
                  f'<div class="head-meta"><div><strong>{stt.get("rows", 0):,}</strong>ledger rows</div>'
                  f'<div><strong>{stt.get("pending", 0)}</strong>scan items waiting</div></div>')
        updates.page_updates(db(), user, {"api_key": api_key(), "model": MODEL, "skill_dir": SKILL_DIR})
    else:
        stack = ('<div class="brief-head"><div class="doc-stack" aria-hidden="true">'
                 '<div class="sheet s1"><div class="ln dark"></div><div class="ln w85"></div><div class="ln w60"></div><div class="ln w85"></div><div class="ln w40"></div><div class="mark"></div></div>'
                 '<div class="sheet s2"><div class="ln dark"></div><div class="ln w60"></div><div class="ln w85"></div><div class="ln w60"></div><div class="ln w85"></div><div class="mark"></div></div>'
                 '<div class="sheet s3"><div class="ln dark"></div><div class="ln w85"></div><div class="ln w40"></div><div class="ln w85"></div><div class="ln w60"></div><div class="mark"></div></div>'
                 '</div>'
                 f'<div class="head-meta"><div><strong>{len(sizes)}</strong>engine files</div>'
                 f'<div><strong>{est_tokens // 1000}k</strong>context tokens</div></div></div>')
        page_head("New audit", "Audit a <em>label.</em>",
                  "Upload the label artwork and the case file. The engine checks each declaration against the current rule text and returns a marked-up report for review.",
                  stack)
        left, right = st.columns([2.1, 1], gap="large")
        with left:
            page_audit(skill_text, est_tokens)
            render_recents(user, role)
        with right:
            render_panel(role, sizes, est_tokens, stamp)

    if show_about:
        about_dialog()


main()
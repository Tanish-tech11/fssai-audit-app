# Cowork Publisher connector (FASSI)

Is setup se client Claude desktop (Cowork / project FASSI) se seedha employee wale web app me rule/regulation changes publish kar sakta hai.

Client flow:

1. Cowork me instruction: "rule/regulation me ye change karo" -> Cowork `get_skill_file` se current text + version leta hai, phir naya engine file text banata hai.
2. Phir instruction: "app me publish kar do" -> Cowork `FASSI Publisher` connector ke `publish_skill_file` (ya `publish_reference_data` / `edit_skill_file`) ko `base_version` ke saath call karta hai. Ye sirf ek **pending proposal** (`skill_proposals`) banata hai, live nahi jata.
3. Admin web app me **Updates and ledger -> Engine files** me proposal ka diff dekhta hai aur **Approve and publish** dabata hai (ya Reject). Approve hone par hi Supabase me naya version (`skill_versions`, `is_current=true`) + `change_log` entry banti hai.
4. Employee jab web app refresh/open karega, `load_skill(skill_stamp)` naya version automatically use karega. Laptop share karne ki zaroorat nahi.

## Is repo me kya add/change hua

| File | Change |
|---|---|
| `mcp_server.py` | Naya remote MCP connector server (bearer token auth, 13 tools) |
| `app.py` | `06_reference_data.xlsx` ka Supabase version support; har audit me `engine_stamp` save + UI me caption |
| `updates.py` | `REFERENCE_NAME` constant |
| `requirements.txt` | `mcp>=2.4,<3` add |

## Step 1: Supabase migration (ek baar)

Supabase SQL Editor me repo ki file `supabase_migrations.sql` ka poora content paste karke run karo. Ye idempotent hai (dobara chalane se kuch kharab nahi hota) aur ye banata hai:

- `audits.engine_stamp` column
- `skill_proposals` table (pending approval proposals; RLS on, sirf service role access)
- `replace_ledger(payload jsonb)` function (atomic ledger import; agar function na ho to ledger import saaf error dega aur purana ledger safe rahega)

Jab tak `replace_ledger` nahi banta, admin Ledger tab se import nahi hoga. Jab tak `skill_proposals` nahi banta, Cowork se publish proposal error dega (live kuch nahi jayega).

## Step 2: MCP service Render par deploy karo

1. Render -> **New +** -> **Web Service** -> wahi private GitHub repo select karo.
2. Name: `fassi-publisher` (kuch bhi).
3. Build command: `pip install -r requirements.txt`
4. Start command: `python mcp_server.py`
5. Health check path: `/health`
6. Environment variables add karo:

| Key | Value |
|---|---|
| `SUPABASE_URL` | app wala hi |
| `SUPABASE_SERVICE_KEY` | app wala hi (service role key) |
| `ANTHROPIC_API_KEY` | app wala hi (drafting ke liye) |
| `ANTHROPIC_MODEL` | optional, default `claude-opus-5-5` |
| `MCP_TOKEN` | lamba random secret, e.g. PowerShell: `-join ((48..57)+(65..90)+(97..122) | Get-Random -Count 48 | % {[char]$_})` |

7. Deploy hone ke baad URL milega: `https://fassi-publisher.onrender.com`
   - Health: `https://fassi-publisher.onrender.com/health`
   - Connector URL: `https://fassi-publisher.onrender.com/mcp`

**Security:** `MCP_TOKEN` sirf connector settings me daalo, kisi prompt/chat me nahi. Service key kabhi employee ya Cowork prompt me na jaye.

## Step 3: Claude desktop me connector add karo

1. Claude desktop -> **Plugins** / Connectors -> **Add custom connector**.
2. Server URL: `https://<actual-service-url>/mcp`
3. Sign-in method: **API key**, API key = `MCP_TOKEN` (poora, bina spaces), Send as: **`Authorization: Bearer`**.
   - Server `Authorization: Bearer <MCP_TOKEN>` aur `X-API-Key: <MCP_TOKEN>` dono accept karta hai.
   - **`?token=` query support hata diya gaya hai** (URL logs me token leak ho sakta tha). Agar kisi purane connector me URL me `?token=` laga tha, use hata kar API key method se dobara add karo.
   - Fallback (agar kisi client ke dialog me API key field na ho): local stdio mode `python mcp_server.py --stdio` (env me SUPABASE/ANTHROPIC keys, `MCP_TOKEN` ki zaroorat nahi).

4. Connect karo. Claude ko tools dikhne chahiye: `get_status`, `get_skill_file`, `publish_skill_file`, `publish_reference_data`, `edit_skill_file`, `list_skill_versions`, `restore_skill_version`, `search_library`, `get_ledger_sheet`, `update_ledger_cell`, `add_ledger_row`, `add_instrument_from_url`, `draft_update`, `apply_update`.

## Step 4: FASSI project me Instructions add karo

Claude desktop project **FASSI** -> Instructions panel me ye paste karo:

```
## Publishing changes to the employee FASSI app (FASSI Publisher connector)

You can send rule/regulation changes to the employee web app with the FASSI Publisher connector tools.
Every publish becomes a pending proposal that an admin must approve in the app.

- Before editing any engine file, call get_skill_file and use the current app text as the source of truth.
  Note the version it returns (for example "repository" or 2); this is the base_version.
- When the user asks to change a rule/regulation: produce the complete updated engine file text,
  keeping every unrelated part exactly as it is.
- When the user asks to update/publish the app ("app me publish kar do", "update the app"):
  call publish_skill_file(file_name, complete_new_content, note, base_version) for each changed markdown
  file, or edit_skill_file(file_name, old_text, new_text, note, base_version) for a small replacement.
  For reference data (06_reference_data.xlsx text) call publish_reference_data(complete_text, note, base_version).
  Always pass base_version and a short note describing the change. Never publish without the user asking.
  If the tool reports a version conflict, call get_skill_file again and redo the edit on the new text.
  If a change is under half or over twice the current size, ask the user before retrying with
  allow_large_change=True and a note explaining why.
  Publishing only creates a PENDING proposal; tell the user an admin must approve it in the app
  (Updates and ledger -> Engine files) before employees see it.
- For a new regulation/notification PDF URL: call add_instrument_from_url, then draft_update,
  show the user the proposal summary, and call apply_update only after the user confirms, with
  confirm=True and all three index lists (use [] for none). If apply_update reports errors, the item
  stays pending; tell the user and retry with the same indices after the cause is fixed.
- For control ledger corrections: use get_ledger_sheet first, then update_ledger_cell or add_ledger_row.
- Never invent a rule, date, page or licence number. Do not say a change is live until it is approved/applied.
```

## Step 5: Test

1. Cowork me bolo: "FASSI app ka status dikhao" -> `get_status` call hona chahiye, engine files + versions + pending proposals dikhne chahiye.
2. Ek chhota test change bolo: "02_schedules.md me [test line] add karo aur app me publish kar do."
   Cowork `get_skill_file` se version lega aur pending proposal banayega (live nahi).
3. Admin login -> **Updates and ledger -> Engine files** -> pending proposal ka diff dekho -> **Approve and publish**. Ab naya version live.
4. Employee apna page refresh kare -> naya version use hona chahiye. Report tab par "Engine version stamp: ..." dikhega.
5. Galat publish ho jaye to admin **Engine files -> Restore an earlier version**, ya Cowork me `restore_skill_version(file, version)` (wo bhi pending proposal banayega; admin approve karega).

## Tool cheat-sheet

| Tool | Kaam |
|---|---|
| `get_status` | engine files, versions, pending proposals, library/ledger stats, recent change log |
| `get_skill_file(file_name)` | current content + version (edit se pehle; version hi `base_version` hai) |
| `publish_skill_file(file_name, content, note, base_version, allow_large_change=False)` | md file ka naya version **pending proposal** ke roop me (admin approve karega) |
| `publish_reference_data(content, note, base_version, allow_large_change=False)` | `06_reference_data.xlsx` sheet text **pending proposal** |
| `edit_skill_file(file_name, old_text, new_text, note, base_version)` | chhota replacement **pending proposal** (poori file bhejne ki zaroorat nahi) |
| `list_skill_versions(file_name)` | version history |
| `restore_skill_version(file_name, version)` | purana version wapas laane ka **pending proposal** |
| `search_library(query, n)` | regulation library pages search |
| `get_ledger_sheet(sheet, limit)` | ledger sheets/rows read |
| `update_ledger_cell(sheet, row_no, column, new_value, reason)` | ek cell update |
| `add_ledger_row(sheet, data, reason)` | nayi ledger row |
| `add_instrument_from_url(url, title, instrument_date, routing, note)` | PDF URL se updates inbox me |
| `draft_update(inbox_id)` | instrument ke against proposed changes (validate + store) |
| `apply_update(inbox_id, confirm, approve_note, skill_edit_indices, ledger_update_indices, ledger_new_row_indices)` | drafted proposal apply + library filing (confirm=True + teeno index lists zaroori; fail par pending rehta hai aur retry safe hai) |

## Notes / limits

- **Admin approval gate:** Cowork se `publish_skill_file`, `publish_reference_data`, `edit_skill_file`, `restore_skill_version` sirf `skill_proposals` me pending proposal banate hain. Admin **Updates and ledger -> Engine files** me diff dekh kar Approve/Reject karta hai. Approve hone par hi `skill_versions` me naya current version banta hai.
- **Version conflict:** `base_version` current version se match nahi hua to proposal reject ho jata hai (stale text par edit overwrite nahi karega). Cowork ko `get_skill_file` dobara call karke naye text par edit karna hoga.
- **Large-change guard:** current file ke size ke 50% se chhota ya 200% se bada content block hota hai, jab tak `allow_large_change=True` + note na diya jaye.
- **File whitelist:** sirf repo ke asli engine files (`*.md` + `06_reference_data.xlsx`) accept hote hain; typo wala naam error deta hai.
- **Apply failure:** `apply_update` me koi bhi step fail ho to inbox item `pending` rehta hai, error `applied_summary` me save hota hai aur progress markers se retry par already-done steps skip hote hain (duplicate rows/edits nahi).
- **Ledger import:** admin Ledger tab ka import `replace_ledger` RPC se single transaction me hota hai. Function na ho to error aata hai aur purana ledger safe rehta hai.
- **Fail-loud rules load:** Supabase configured hone par agar published rules fetch nahi hue to app audit rokti hai aur Retry button dikhati hai (chupchaap purani repo copy use nahi karti). Sirf Supabase env missing (local dev) par repo copy chalti hai.
- **Token security:** server sirf `Authorization: Bearer` ya `X-API-Key` header accept karta hai; `?token=` URL support nahi hai; uvicorn access log off hai. Token kabhi expose hua ho to Render me `MCP_TOKEN` rotate karke connector me naya token dalo.
- **Reference data format:** `publish_reference_data` ko text chahiye, is format me:
  ```
  ## Sheet: SheetName
  Col1 | Col2 | Col3
  value1 | value2 | value3
  ```
- **Regulation PDF + rule text saath me:** naya instrument URL se aaye to `add_instrument_from_url` + `draft_update` + `apply_update` use karo; `apply_update` library PDF bhi file karta hai aur skill edits bhi karta hai. Sirf library PDF badalne se audit findings nahi badlengi kyunki audit prompt `skills/*.md` + reference data padhta hai.
- **FMCG routing:** FMCG-only instrument is engine me apply nahi hota (existing app rule).
- **In-flight audits:** jo audit publish se pehle shuru hua tha wo purane version par hi complete hoga.
- **Employee app:** employee ko koi naya login/software nahi chahiye; sirf web app refresh.

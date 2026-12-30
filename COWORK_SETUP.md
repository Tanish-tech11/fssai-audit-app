# Cowork Publisher connector (FASSI)

Is setup se client Claude desktop (Cowork / project FASSI) se seedha employee wale web app me rule/regulation changes publish kar sakta hai.

Client flow:

1. Cowork me instruction: "rule/regulation me ye change karo" -> Cowork naya engine file text banata hai.
2. Phir instruction: "app me publish kar do" -> Cowork `FASSI Publisher` connector ka tool call karta hai.
3. Supabase me naya version (`skill_versions`, `is_current=true`) + `change_log` entry ban jati hai.
4. Employee jab web app refresh/open karega, `load_skill(skill_stamp)` naya version automatically use karega. Laptop share karne ki zaroorat nahi.

## Is repo me kya add/change hua

| File | Change |
|---|---|
| `mcp_server.py` | Naya remote MCP connector server (bearer token auth, 13 tools) |
| `app.py` | `06_reference_data.xlsx` ka Supabase version support; har audit me `engine_stamp` save + UI me caption |
| `updates.py` | `REFERENCE_NAME` constant |
| `requirements.txt` | `mcp>=2.4,<3` add |

## Step 1: Supabase migration (ek baar)

Supabase SQL Editor me chalao:

```sql
alter table audits add column if not exists engine_stamp text;
```

(Column na bhi ho to app chal jayega; bas engine version save nahi hoga.)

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

1. Claude desktop -> **Plugins** / Connectors -> **Find and add more plugins** -> **Add custom connector**.
2. Server URL: `https://<actual-service-url>/mcp?token=<MCP_TOKEN>` (query me token isliye ki is dialog me sirf URL field hota hai).
   - Agar future me header/API key ka option mile to `Authorization: Bearer <MCP_TOKEN>` ya `X-API-Key: <MCP_TOKEN>` bhi chalta hai.
   - Sirf URL wale dialog me `?token=` lagana zaroori hai. Token secret hai, is URL ko share mat karo.
   - Fallback (agar query token bhi na chale): client ke PC par local stdio mode `python mcp_server.py --stdio` (env me SUPABASE/ANTHROPIC keys, `MCP_TOKEN` ki zaroorat nahi).

5. Connect karo. Claude ko tools dikhne chahiye: `get_status`, `get_skill_file`, `publish_skill_file`, `publish_reference_data`, `list_skill_versions`, `restore_skill_version`, `search_library`, `get_ledger_sheet`, `update_ledger_cell`, `add_ledger_row`, `add_instrument_from_url`, `draft_update`, `apply_update`.

## Step 4: FASSI project me Instructions add karo

Claude desktop project **FASSI** -> Instructions panel me ye paste karo:

```
## Publishing changes to the employee FASSI app (FASSI Publisher connector)

You can publish rule/regulation changes to the employee web app with the FASSI Publisher connector tools.

- Read the current app text with get_skill_file before editing; the app text is the source of truth.
- When the user asks to change a rule/regulation: produce the complete updated engine file text,
  keeping every unrelated part exactly as it is.
- When the user asks to update/publish the app ("app me publish kar do", "update the app"):
  call publish_skill_file(file_name, complete_new_content, note) for each changed markdown file.
  For reference data (06_reference_data.xlsx text) call publish_reference_data(complete_text, note).
  Always pass a short note describing the change. Never publish without the user asking.
- For a new regulation/notification PDF URL: call add_instrument_from_url, then draft_update,
  show the user the proposal summary, and call apply_update only when the user confirms.
- For control ledger corrections: use get_ledger_sheet first, then update_ledger_cell or add_ledger_row.
- Never invent a rule, date, page or licence number.
```

## Step 5: Test

1. Cowork me bolo: "FASSI app ka status dikhao" -> `get_status` call hona chahiye, engine files + versions dikhne chahiye.
2. Ek chhota test change bolo: "02_schedules.md me [test line] add karo aur app me publish kar do."
3. App ke admin login -> **Updates and ledger -> Engine files** me naya version dikhna chahiye.
4. Employee apna page refresh kare -> naya version use hona chahiye. Report tab par "Engine version stamp: ..." dikhega.
5. Galat publish ho jaye to admin **Engine files -> Restore an earlier version**, ya Cowork me `restore_skill_version(file, version)`.

## Tool cheat-sheet

| Tool | Kaam |
|---|---|
| `get_status` | engine files, versions, library/ledger stats, recent change log |
| `get_skill_file(file_name)` | current content + version (edit se pehle) |
| `publish_skill_file(file_name, content, note)` | md file ka naya version publish |
| `publish_reference_data(content, note)` | `06_reference_data.xlsx` ka sheet text publish |
| `list_skill_versions(file_name)` | version history |
| `restore_skill_version(file_name, version)` | purana version wapas |
| `search_library(query, n)` | regulation library pages search |
| `get_ledger_sheet(sheet, limit)` | ledger sheets/rows read |
| `update_ledger_cell(sheet, row_no, column, new_value, reason)` | ek cell update |
| `add_ledger_row(sheet, data, reason)` | nayi ledger row |
| `add_instrument_from_url(url, title, instrument_date, routing, note)` | PDF URL se updates inbox me |
| `draft_update(inbox_id)` | instrument ke against proposed changes |
| `apply_update(inbox_id, approve_note, ...)` | proposal apply + library filing |

## Notes / limits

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

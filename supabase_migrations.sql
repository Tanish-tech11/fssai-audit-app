-- FASSI audit app: publisher/engine migrations.
-- Run this once in Supabase -> SQL Editor (safe to run again).

-- 1. Which engine version produced each audit (used by app + history).
alter table audits add column if not exists engine_stamp text;

-- 2. Versioned engine files (already present on the live project; kept for fresh projects).
create table if not exists skill_versions (
    id bigserial primary key,
    file_name text not null,
    version integer not null,
    content text not null,
    created_by text,
    note text,
    update_id bigint,
    is_current boolean not null default false,
    created_at timestamptz not null default now(),
    unique (file_name, version)
);

-- 3. Pending Cowork proposals. Nothing published from the connector goes live until an admin
--    approves the proposal in Updates and ledger -> Engine files.
create table if not exists skill_proposals (
    id bigserial primary key,
    file_name text not null,
    base_version text not null,
    content text not null,
    note text,
    proposed_by text,
    status text not null default 'pending',
    created_at timestamptz not null default now(),
    decided_by text,
    decided_at timestamptz,
    decision_note text
);
create index if not exists skill_proposals_status_idx on skill_proposals (status, file_name);
alter table skill_proposals enable row level security;

-- 4. Atomic control-ledger import: deletes the old ledger and inserts the new sheets/rows in ONE
--    transaction. If anything fails, the old ledger stays exactly as it was.
create or replace function replace_ledger(payload jsonb)
returns integer
language plpgsql
security definer
set search_path = public
as $$
declare
    s jsonb;
    r jsonb;
    n integer := 0;
    headers_is_array boolean := false;
begin
    if payload is null or jsonb_typeof(payload) <> 'array' then
        raise exception 'replace_ledger: payload must be a JSON array of sheets';
    end if;
    select (data_type = 'ARRAY') into headers_is_array
    from information_schema.columns
    where table_schema = 'public' and table_name = 'ledger_sheets' and column_name = 'headers';
    delete from ledger_rows;
    delete from ledger_sheets;
    for s in select value from jsonb_array_elements(payload) loop
        if coalesce(headers_is_array, false) then
            insert into ledger_sheets (sheet, headers, position)
            values (s->>'sheet',
                    array(select jsonb_array_elements_text(coalesce(s->'headers', '[]'::jsonb))),
                    coalesce((s->>'position')::integer, 0));
        else
            insert into ledger_sheets (sheet, headers, position)
            values (s->>'sheet', coalesce(s->'headers', '[]'::jsonb), coalesce((s->>'position')::integer, 0));
        end if;
        for r in select value from jsonb_array_elements(coalesce(s->'rows', '[]'::jsonb)) loop
            insert into ledger_rows (sheet, row_no, data)
            values (s->>'sheet', (r->>'row_no')::integer, coalesce(r->'data', '{}'::jsonb));
            n := n + 1;
        end loop;
    end loop;
    return n;
end;
$$;

revoke all on function replace_ledger(jsonb) from public;
revoke all on function replace_ledger(jsonb) from anon;
revoke all on function replace_ledger(jsonb) from authenticated;
grant execute on function replace_ledger(jsonb) to service_role;

-- BotBhai database (Supabase free tier: 500 MB Postgres — enough for ~1M messages)
-- Run once in Supabase → SQL Editor. Only the server (service-role key in Netlify env) touches these tables.

create extension if not exists pgcrypto;

-- One row per paying business (clinic, salon, agency, gym, exam kit)
create table if not exists clients (
  id               uuid primary key default gen_random_uuid(),
  name             text not null,
  niche            text not null check (niche in ('salon','realestate','gym','examkits')),
  phone_number_id  text unique,             -- WhatsApp Cloud API "Phone number ID" of this client's number
  owner_whatsapp   text,                    -- owner's number in international format, e.g. 919876543210 (gets booking alerts)
  dashboard_token  text,                   -- write-only (A131): a trigger stores its SHA-256 in dashboard_key_hash and blanks it
  config           jsonb not null default '{}'::jsonb,  -- overrides: business, address, hours, phone, catalog, review_link, ads_rules, ads_autopilot, voice_followup…
  waba_id          text,                    -- WhatsApp Business Account ID (for creating templates)
  meta_page_id     text unique,             -- Facebook Page that runs the lead ads
  meta_ad_account_id text,                  -- ad account number without act_
  active           boolean not null default true,
  created_at       timestamptz not null default now()
);

-- Conversation memory: where each customer is in the flow
create table if not exists sessions (
  client_id  uuid references clients(id) on delete cascade,
  contact    text not null,                 -- customer's WhatsApp number (wa_id) or web visitor id
  state      jsonb not null,
  updated_at timestamptz not null default now(),
  primary key (client_id, contact)
);

-- Leads: one row per customer per client, updated as they move cold → warm → hot
create table if not exists leads (
  id          uuid primary key default gen_random_uuid(),
  client_id   uuid references clients(id) on delete cascade,
  contact     text not null,
  name        text,
  score       text not null default 'cold' check (score in ('cold','warm','hot')),
  status      text not null default 'new',  -- new | booked | callback | quiz_done | opted_out | won | lost
  details     jsonb not null default '{}'::jsonb, -- service, date, slot, bhk, budget, goal, score…
  source      text not null default 'whatsapp', -- whatsapp | web | voice | meta_ads | instagram_comment | facebook_comment
  marketing_opt_in boolean not null default false,  -- replied OFFERS; required for promotional templates (DPDP + WhatsApp policy)
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now(),
  unique (client_id, contact)
);
create index if not exists leads_client_updated on leads (client_id, updated_at desc);

-- Message log (for the dashboard's conversation view and for improving FAQs)
create table if not exists messages (
  id         bigserial primary key,
  client_id  uuid references clients(id) on delete cascade,
  contact    text not null,
  direction  text not null check (direction in ('in','out')),
  body       text,
  created_at timestamptz not null default now()
);
create index if not exists messages_client_contact on messages (client_id, contact, created_at);

-- Shared inbox (A04 / P1-W2-02). Column ideas from ArnasDon/wacrm migrations (MIT, © its authors):
-- an explicit bot/human/resolved status next to the engine's humanUntil timer, who owns the chat, and private notes.
-- Safe to re-run on an existing database.
alter table clients add column if not exists ig_user_id text unique; -- Instagram professional account id (A100 comment → DM webhooks)
alter table sessions add column if not exists status text not null default 'bot';
alter table sessions add column if not exists assigned_to text;       -- staff first name, e.g. 'Lakshmi'
alter table sessions add column if not exists human_until timestamptz; -- mirror of state.humanUntil (bot paused until)
alter table sessions add column if not exists notes text;              -- private to the salon, never sent to the customer
alter table sessions add column if not exists last_inbound_at timestamptz; -- WhatsApp 24-hour customer-service window
do $$ begin
  alter table sessions add constraint sessions_status_check check (status in ('bot','human','resolved'));
exception when duplicate_object then null; end $$;
update sessions set status = 'human', human_until = (state->>'humanUntil')::timestamptz
  where state->>'humanUntil' is not null and (state->>'humanUntil')::timestamptz > now() and status = 'bot';
create index if not exists sessions_inbox on sessions (client_id, status, updated_at desc);
alter table messages add column if not exists author text not null default 'bot';
-- A87: 'ai' = a bot reply whose intent the free AI fallback chose, shown to the owner as "AI" in the inbox.
alter table messages drop constraint if exists messages_author_check;
alter table messages add constraint messages_author_check check (author in ('customer','bot','staff','ai'));
update messages set author = 'customer' where direction = 'in' and author = 'bot'; -- rows logged before this column existed

-- Meta tokens live in Supabase Vault (encrypted at rest), never in a plain table (REA audit #8, A51).
-- Vault is built into every Supabase project (schema "vault"). One secret per client and kind, named client:<uuid>:<kind>:
--   meta_page = long-lived Page token (leads_retrieval) · meta_ads = System User token (ads_read / ads_management).
-- Save or rotate a token yourself in Supabase → SQL Editor (never paste it into chat or the repo):
--   select set_client_token('<client uuid>', 'meta_page', '<token>');   -- pass null to delete it
create or replace function set_client_token(p_client uuid, p_kind text, p_token text)
returns void language plpgsql security definer set search_path = public as $$
declare n text; sid uuid;
begin
  if p_kind is null or p_kind not in ('meta_page', 'meta_ads') then raise exception 'unknown token kind %', p_kind using errcode = 'invalid_parameter_value'; end if;
  if not exists (select 1 from clients where id = p_client) then raise exception 'unknown client' using errcode = 'foreign_key_violation'; end if;
  n := 'client:' || p_client || ':' || p_kind;
  select id into sid from vault.secrets where name = n;
  if coalesce(p_token, '') = '' then delete from vault.secrets where id = sid; return; end if;
  if sid is null then perform vault.create_secret(p_token, n, 'BotBhai ' || p_kind || ' token');
  else perform vault.update_secret(sid, p_token); end if;
end $$;
-- The only way the server reads a token: POST /rest/v1/rpc/client_token (service-role key, Netlify only).
create or replace function client_token(p_client uuid, p_kind text)
returns text language sql stable security definer set search_path = public as $$
  select decrypted_secret from vault.decrypted_secrets where p_kind in ('meta_page', 'meta_ads') and name = 'client:' || p_client || ':' || p_kind $$;
-- One-time move of tokens from the old plain-text client_secrets table (safe to re-run; drops the table when done).
create or replace function migrate_client_secrets()
returns void language plpgsql security definer set search_path = public as $$
declare r record;
begin
  if to_regclass('public.client_secrets') is null then return; end if;
  for r in execute 'select client_id, meta_page_token, meta_ads_token from public.client_secrets' loop
    if coalesce(r.meta_page_token, '') <> '' then perform set_client_token(r.client_id, 'meta_page', r.meta_page_token); end if;
    if coalesce(r.meta_ads_token, '') <> '' then perform set_client_token(r.client_id, 'meta_ads', r.meta_ads_token); end if;
  end loop;
  execute 'drop table public.client_secrets';
end $$;
-- Deleting a client deletes its secrets.
create or replace function drop_client_tokens() returns trigger language plpgsql security definer set search_path = public as $$
begin delete from vault.secrets where name like 'client:' || old.id || ':%'; return old; end $$;
drop trigger if exists clients_drop_tokens on clients;
create trigger clients_drop_tokens after delete on clients for each row execute function drop_client_tokens();
revoke execute on function set_client_token(uuid, text, text) from public, anon, authenticated;
revoke execute on function client_token(uuid, text) from public, anon, authenticated;
revoke execute on function migrate_client_secrets() from public, anon, authenticated;
revoke execute on function drop_client_tokens() from public, anon, authenticated;
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    revoke execute on function set_client_token(uuid, text, text) from service_role;  -- writes only from the SQL editor
    revoke execute on function migrate_client_secrets() from service_role;
    grant execute on function client_token(uuid, text) to service_role;
  end if;
end $$;
select migrate_client_secrets();

-- Daily ad results (ads bot)
create table if not exists ad_stats (
  id bigserial primary key, client_id uuid references clients(id) on delete cascade,
  day date not null, ad_id text, ad_name text, spend numeric, leads int, cpl numeric, verdict text,
  created_at timestamptz not null default now()
);

-- Calendar: one row per booked slot (capacity = config.capacity chairs/trainers per slot)
create table if not exists bookings (
  id uuid primary key default gen_random_uuid(), client_id uuid references clients(id) on delete cascade,
  contact text not null, name text, service text, date_iso date not null, slot text not null,
  status text not null default 'confirmed' check (status in ('confirmed','rescheduled','cancelled','completed','no_show')),
  source text not null default 'whatsapp',        -- whatsapp | web | voice
  confirmed_at timestamptz,                      -- customer replied 1/Confirm to the reminder
  created_at timestamptz not null default now()
);

-- Webhook idempotency: Meta retries deliveries; each message id / lead id is processed once
create table if not exists processed (wamid text primary key, at timestamptz not null default now());

-- Atomic booking: capacity is checked under a per-slot lock, so two customers can never take the last chair.
create or replace function book_slot(p_client uuid, p_contact text, p_name text, p_service text, p_date date, p_slot text,
                                     p_capacity int, p_source text default 'whatsapp', p_replaces_date date default null, p_replaces_slot text default null)
returns boolean language plpgsql security definer set search_path = public as $$
declare taken int;
begin
  perform pg_advisory_xact_lock(hashtext(p_client::text || p_date::text || ':day')); -- one lock per salon-day: book_interval uses it too
  -- the same customer's answer sent twice: they already hold this slot, so it is booked (no second chair, no "grabbed")
  if exists (select 1 from bookings where client_id = p_client and contact = p_contact and date_iso = p_date and slot = p_slot and status = 'confirmed') then
    return true;
  end if;
  select count(*) into taken from bookings
   where client_id = p_client and date_iso = p_date and slot = p_slot and status = 'confirmed'
     and not (p_replaces_date = p_date and p_replaces_slot = p_slot and contact = p_contact);
  if taken >= greatest(p_capacity, 1) then return false; end if;
  if p_replaces_date is not null then
    update bookings set status = 'rescheduled'
     where client_id = p_client and contact = p_contact and date_iso = p_replaces_date and slot = p_replaces_slot and status = 'confirmed';
  end if;
  insert into bookings (client_id, contact, name, service, date_iso, slot, status, source)
  values (p_client, p_contact, p_name, p_service, p_date, p_slot, 'confirmed', p_source);
  return true;
end $$;
revoke execute on function book_slot from public, anon, authenticated;
create index if not exists bookings_slot on bookings (client_id, date_iso, slot) where status = 'confirmed';

-- A122 "Paid" button: the owner marks a booking paid (cash/UPI) and the A121 receipt takes the next number from this
-- shop's own series (one per financial year, Rule 46(b)/49(b): consecutive, never repeated).
alter table bookings add column if not exists paid_at timestamptz;
alter table bookings add column if not exists paid_method text check (paid_method in ('cash','upi'));
alter table bookings add column if not exists amount_paise bigint check (amount_paise > 0);
alter table bookings add column if not exists receipt_fy text;
alter table bookings add column if not exists receipt_no int;
create table if not exists receipt_counters (
  client_id uuid not null references clients(id) on delete cascade, fy text not null check (fy ~ '^[0-9]{4}$'),
  last int not null default 0, primary key (client_id, fy)
);
-- Lock the booking, number it once. A second tap (or two phones at once) gets the same number back with fresh = false,
-- so the customer never gets two receipts and the series never skips.
create or replace function mark_paid(p_client uuid, p_booking uuid, p_method text, p_amount bigint, p_fy text)
returns jsonb language plpgsql security definer set search_path = public, pg_temp as $$
declare b bookings; v_seq int;
begin
  if p_method not in ('cash','upi') or p_amount is null or p_amount <= 0 or p_fy !~ '^[0-9]{4}$' then
    return jsonb_build_object('error', 'bad_input');
  end if;
  select * into b from bookings where id = p_booking and client_id = p_client for update;
  if not found then return jsonb_build_object('error', 'not_found'); end if;
  if b.paid_at is not null then
    return jsonb_build_object('fresh', false, 'n', b.receipt_no, 'fy', b.receipt_fy, 'paid_at', b.paid_at, 'amount_paise', b.amount_paise, 'method', b.paid_method);
  end if;
  if b.status in ('cancelled','rescheduled') then return jsonb_build_object('error', 'not_payable'); end if;
  insert into receipt_counters (client_id, fy, last) values (p_client, p_fy, 1)
    on conflict (client_id, fy) do update set last = receipt_counters.last + 1 returning last into v_seq;
  update bookings set paid_at = now(), paid_method = p_method, amount_paise = p_amount, receipt_fy = p_fy, receipt_no = v_seq,
         status = 'completed' where id = b.id returning * into b;
  return jsonb_build_object('fresh', true, 'n', v_seq, 'fy', p_fy, 'paid_at', b.paid_at, 'amount_paise', p_amount, 'method', p_method);
end $$;
revoke execute on function mark_paid from public, anon, authenticated;

-- Rate limiter for the public website chat (anyone on the internet can call it).
-- rate_hit returns false once a key has had p_max hits inside the last p_window_s seconds.
create table if not exists rate_hits (key text not null, at timestamptz not null default now());
create index if not exists rate_hits_key_at on rate_hits (key, at);
create or replace function rate_hit(p_key text, p_window_s int, p_max int)
returns boolean language plpgsql security definer set search_path = public as $$
declare n int;
begin
  perform pg_advisory_xact_lock(hashtext(p_key));
  select count(*) into n from rate_hits where key = p_key and at > now() - make_interval(secs => p_window_s);
  if n >= p_max then return false; end if;
  insert into rate_hits (key) values (p_key);
  return true;
end $$;
revoke execute on function rate_hit from public, anon, authenticated;

-- Members / students with an expiry or fee date (gym renewals, coaching instalments). Import from Excel via Supabase table editor.
create table if not exists members (
  id uuid primary key default gen_random_uuid(), client_id uuid references clients(id) on delete cascade,
  phone text not null, name text, plan text, expires_on date, opted_out boolean not null default false, marketing_opt_in boolean not null default false,
  reminders jsonb not null default '{}'::jsonb, unique (client_id, phone)
);

-- Work queue for agents that run elsewhere (voice caller)
create table if not exists jobs (
  id bigserial primary key, client_id uuid references clients(id) on delete cascade,
  type text not null, payload jsonb not null, run_at timestamptz not null default now(),
  status text not null default 'queued', result jsonb, created_at timestamptz not null default now()
);
-- Composite B-Tree scale indexes (27 Dec 2026): avoid full-table scans on high-traffic lookups & queue polling.
create index if not exists bookings_client_contact on bookings (client_id, contact, date_iso desc);
create index if not exists members_client_expires on members (client_id, expires_on) where opted_out = false;
create index if not exists jobs_queue_poll on jobs (status, run_at) where status = 'queued';
create index if not exists ad_stats_client_day on ad_stats (client_id, day desc);

-- Billing (A05 / P1-W2-06): Kalpa Labs → salon invoices. "Invoice" (no GST: CGST Act s.32(1)), Udyam on every invoice,
-- one series per financial year KL/26-27/001 (≤ 16 characters). Rules + sources: 01-botbhai/research/billing-scan.md
create table if not exists invoice_counters (fy text primary key, last int not null default 0);
create table if not exists invoices (
  id          uuid primary key default gen_random_uuid(),
  client_id   uuid not null references clients(id) on delete restrict,  -- invoices outlive a cancelled client (books)
  number      text unique not null check (number ~ '^KL/[0-9]{2}-[0-9]{2}/[0-9]{3,6}$' and length(number) <= 16),
  issued_on   date not null default (now() at time zone 'Asia/Kolkata')::date,
  due_on      date,
  period      text,                               -- e.g. 'Nov 2026'
  bill_to     jsonb not null,                     -- name/address/phone as they were on the invoice date
  lines       jsonb not null,                     -- [{desc, qty, rate_paise}]
  total_paise bigint not null check (total_paise > 0),
  status      text not null default 'due' check (status in ('due','paid','void')),  -- void keeps the number: never delete
  paid_on     date,
  paid_ref    text,                               -- UPI reference (UTR) typed by Akhil; never a bank account number
  view_key    text unique not null default encode(gen_random_bytes(16), 'hex'),       -- the salon's no-login link
  sent_at     timestamptz,
  created_at  timestamptz not null default now()
);
create index if not exists invoices_client on invoices (client_id, issued_on desc);
-- Number + insert in one transaction, so the series never skips or repeats.
create or replace function create_invoice(p_client uuid, p_issued date, p_due date, p_period text, p_bill_to jsonb, p_lines jsonb, p_total bigint)
returns invoices language plpgsql security definer set search_path = public as $$
declare v_fy text; v_seq int; v_row invoices;
begin
  v_fy := to_char(p_issued - interval '3 months', 'YY') || '-' || to_char(p_issued + interval '9 months', 'YY');
  insert into invoice_counters (fy, last) values (v_fy, 1)
    on conflict (fy) do update set last = invoice_counters.last + 1 returning last into v_seq;
  insert into invoices (client_id, number, issued_on, due_on, period, bill_to, lines, total_paise)
  values (p_client, 'KL/' || v_fy || '/' || lpad(v_seq::text, 3, '0'), p_issued, p_due, p_period, p_bill_to, p_lines, p_total)
  returning * into v_row;
  return v_row;
end $$;
revoke execute on function create_invoice from public, anon, authenticated;

-- Audit log (Kalpa checks 101/102, A221): append-only record of who changed a client's keys, numbers, on/off state and
-- every invoice change. Never holds a token itself. Only the SQL editor (postgres) and service_role can read it.
create table if not exists audit_log (
  id        bigserial primary key,
  at        timestamptz not null default now(),
  client_id uuid,                                  -- kept after a client is deleted (no foreign key on purpose)
  action    text not null check (length(action) <= 40),
  detail    jsonb not null default '{}'::jsonb,
  by_role   text not null default current_user
);
create index if not exists audit_log_client_at on audit_log (client_id, at desc);
-- Append-only, except the data-retention promise (web/legal/data-retention.html: access logs kept 1 year, then deleted):
-- rows older than a year may be deleted, which core/functions/housekeeping.js does daily (audit 17 Dec 2026).
create or replace function audit_append_only() returns trigger language plpgsql set search_path = public, pg_temp as $$
begin
  if tg_op = 'DELETE' and old.at < now() - interval '1 year' then return old; end if;
  raise exception 'audit_log is append-only' using errcode = 'insufficient_privilege';
end $$;
drop trigger if exists audit_log_no_change on audit_log;
create trigger audit_log_no_change before update or delete on audit_log for each row execute function audit_append_only();
create or replace function audit_clients() returns trigger language plpgsql security definer set search_path = public, pg_temp as $$
begin
  if tg_op = 'DELETE' then
    insert into audit_log (client_id, action, detail) values (old.id, 'client_deleted', jsonb_build_object('name', old.name));
    return old;
  end if;
  if tg_op = 'INSERT' then
    insert into audit_log (client_id, action) values (new.id, 'client_created');
  else
    if new.dashboard_key_hash is distinct from old.dashboard_key_hash then
      insert into audit_log (client_id, action) values (new.id, case when new.dashboard_key_hash is null then 'dashboard_key_revoked' else 'dashboard_key_rotated' end);
    end if;
    if new.active is distinct from old.active then insert into audit_log (client_id, action, detail) values (new.id, 'active_changed', jsonb_build_object('active', new.active)); end if;
    if new.owner_whatsapp is distinct from old.owner_whatsapp or new.phone_number_id is distinct from old.phone_number_id then
      insert into audit_log (client_id, action) values (new.id, 'numbers_changed');
    end if;
  end if;
  return new;
end $$;
drop trigger if exists clients_audit on clients;
create trigger clients_audit after insert or update or delete on clients for each row execute function audit_clients();
create or replace function audit_invoices() returns trigger language plpgsql security definer set search_path = public, pg_temp as $$
begin
  if tg_op = 'INSERT' then
    insert into audit_log (client_id, action, detail) values (new.client_id, 'invoice_created', jsonb_build_object('number', new.number, 'total_paise', new.total_paise));
  elsif new.status is distinct from old.status or new.total_paise is distinct from old.total_paise then
    insert into audit_log (client_id, action, detail) values (new.client_id, 'invoice_' || new.status,
      jsonb_build_object('number', new.number, 'from', old.status, 'total_paise', new.total_paise));
  end if;
  return new;
end $$;
drop trigger if exists invoices_audit on invoices;
create trigger invoices_audit after insert or update on invoices for each row execute function audit_invoices();
-- Secret rotation (check 101): a leaked dashboard/inbox link stops working at once. Run in the SQL editor:
--   select rotate_dashboard_token('<client id>');   → new key; send the owner the new link.
create or replace function rotate_dashboard_token(p_client uuid) returns text language plpgsql security definer set search_path = public, pg_temp as $$
declare v text := encode(gen_random_bytes(18), 'hex');
begin
  update clients set dashboard_token = v where id = p_client;
  if not found then raise exception 'no such client'; end if;
  return v;
end $$;
revoke execute on function rotate_dashboard_token(uuid) from public, anon, authenticated;
revoke execute on function audit_clients() from public, anon, authenticated;
revoke execute on function audit_invoices() from public, anon, authenticated;

-- A287 message cost meter: Meta's pricing object from each delivery webhook. No phone number, no text.
create table if not exists wa_charges (
  wamid text primary key,                         -- Meta message id; delivered + read arrive for one message, kept once
  client_id uuid references clients(id) on delete cascade,
  category text not null check (category in ('marketing','utility','authentication','service','other')),
  type text not null default '',                  -- regular | free_customer_service | free_entry_point
  billable boolean not null default false,
  at timestamptz not null default now()
);
create index if not exists wa_charges_client_at on wa_charges (client_id, at);

-- A131 Owner logins + roles (BLUEPRINT §3). Sign-in is Supabase Auth (phone OTP or email magic link). A person can see a
-- salon's rows only through client_users: 'owner' = everything for that salon incl. billing; 'staff' = inbox + calendar
-- only (sessions, leads, messages, bookings); kalpa_admins = read-only support view of every salon. Writes still go only
-- through the server functions (service_role). Proof: supabase/test.sql "A131" block.
alter table clients alter column dashboard_token drop not null;
alter table clients alter column dashboard_token drop default;
alter table clients add column if not exists dashboard_key_hash text unique; -- SHA-256 (hex) of the owner's dashboard key
alter table clients add column if not exists owner_code_hash text;           -- SHA-256 of the key's first 8 characters (Telegram /owner)
create or replace function hash_dashboard_key() returns trigger language plpgsql set search_path = public, pg_temp as $$
begin
  if new.dashboard_token is not null then
    if new.dashboard_token !~ '^[A-Za-z0-9-]{16,64}$' then raise exception 'dashboard key must be 16-64 letters, digits or -' using errcode = 'check_violation'; end if;
    new.dashboard_key_hash := encode(sha256(convert_to(lower(new.dashboard_token), 'UTF8')), 'hex');
    new.owner_code_hash := encode(sha256(convert_to(lower(left(new.dashboard_token, 8)), 'UTF8')), 'hex');
    new.dashboard_token := null;   -- the plain key is never stored; rotate_dashboard_token() shows it once
  end if;
  return new;
end $$;
drop trigger if exists clients_hash_key on clients;
create trigger clients_hash_key before insert or update of dashboard_token on clients for each row execute function hash_dashboard_key();
update clients set dashboard_token = dashboard_token where dashboard_token is not null; -- old plain keys → hashes (old links keep working)
-- A leaked link stops working at once and no new one is made:  select revoke_dashboard_key('<client id>');
create or replace function revoke_dashboard_key(p_client uuid) returns void language plpgsql security definer set search_path = public, pg_temp as $$
begin
  update clients set dashboard_key_hash = null, owner_code_hash = null where id = p_client;
  if not found then raise exception 'no such client'; end if;
end $$;
revoke execute on function revoke_dashboard_key(uuid) from public, anon, authenticated;

create table if not exists client_users (
  client_id uuid not null references clients(id) on delete cascade,
  user_id   uuid not null references auth.users(id) on delete cascade,
  role      text not null check (role in ('owner','staff')),
  added_at  timestamptz not null default now(),
  primary key (client_id, user_id)
);
create index if not exists client_users_user on client_users (user_id);
create table if not exists kalpa_admins (user_id uuid primary key references auth.users(id) on delete cascade, added_at timestamptz not null default now());
-- Who is this signed-in person for this salon? 'kalpa_admin' | 'owner' | 'staff' | null. security definer so the policies
-- below can read client_users/kalpa_admins without opening those tables up.
create or replace function is_kalpa_admin() returns boolean language sql stable security definer set search_path = public, pg_temp as $$
  select auth.uid() is not null and exists (select 1 from kalpa_admins where user_id = auth.uid()) $$;
create or replace function client_role(p_client uuid) returns text language sql stable security definer set search_path = public, pg_temp as $$
  select case when is_kalpa_admin() then 'kalpa_admin'
              else (select role from client_users where client_id = p_client and user_id = auth.uid()) end $$;
revoke execute on function is_kalpa_admin(), client_role(uuid) from public, anon;
grant execute on function is_kalpa_admin(), client_role(uuid) to authenticated;
do $$ begin if exists (select 1 from pg_roles where rolname = 'service_role') then
  grant execute on function is_kalpa_admin(), client_role(uuid) to service_role; end if; end $$;

-- Every sign-in is logged: Supabase Auth adds one auth.sessions row per sign-in (token refreshes reuse it; unverified 9 Dec,
-- checked by K309 and on the first live sign-in). Skipped where auth.sessions does not exist.
create or replace function audit_login() returns trigger language plpgsql security definer set search_path = public, pg_temp as $$
begin
  insert into audit_log (client_id, action, detail, by_role)
    select cu.client_id, 'login', jsonb_build_object('user', new.user_id, 'role', cu.role), 'authenticated'
      from client_users cu where cu.user_id = new.user_id;
  if exists (select 1 from kalpa_admins where user_id = new.user_id) then
    insert into audit_log (action, detail, by_role) values ('login', jsonb_build_object('user', new.user_id, 'role', 'kalpa_admin'), 'authenticated');
  end if;
  return new;
end $$;
revoke execute on function audit_login() from public, anon, authenticated;
do $$ begin if to_regclass('auth.sessions') is not null then
  execute 'drop trigger if exists kalpa_audit_login on auth.sessions';
  execute 'create trigger kalpa_audit_login after insert on auth.sessions for each row execute function public.audit_login()';
end if; end $$;
-- Every human takeover of a chat (and hand-back to the bot) is logged with who did it; no customer number or text.
create or replace function audit_takeover() returns trigger language plpgsql security definer set search_path = public, pg_temp as $$
begin
  if new.status is distinct from old.status and 'human' in (new.status, old.status) then
    insert into audit_log (client_id, action, detail) values (new.client_id, case when new.status = 'human' then 'takeover' else 'handback' end,
      jsonb_build_object('user', auth.uid(), 'assigned_to', left(new.assigned_to, 40), 'to', new.status));
  end if;
  return new;
end $$;
revoke execute on function audit_takeover() from public, anon, authenticated;
drop trigger if exists sessions_takeover on sessions;
create trigger sessions_takeover after update of status on sessions for each row execute function audit_takeover();

-- Lock everything down: no public access. The anon key can read nothing.
alter table clients  enable row level security;
alter table sessions enable row level security;
alter table leads    enable row level security;
alter table messages enable row level security;
alter table ad_stats enable row level security;
alter table members enable row level security;
alter table jobs enable row level security;
alter table bookings enable row level security;
alter table processed enable row level security;
alter table rate_hits enable row level security;
alter table invoice_counters enable row level security;
alter table receipt_counters enable row level security;
alter table invoices enable row level security;
alter table audit_log enable row level security;
alter table wa_charges enable row level security;
revoke all on audit_log from anon, authenticated;
-- A131 read policies for signed-in people (authenticated). No insert/update/delete for them anywhere: the server
-- functions (service_role, which skips RLS) do every write. anon gets nothing.
alter table client_users enable row level security;
alter table kalpa_admins enable row level security;
revoke all on clients, sessions, leads, messages, ad_stats, members, jobs, bookings, processed, rate_hits, invoice_counters,
  receipt_counters, invoices, wa_charges, client_users, kalpa_admins from anon, authenticated;
grant select (id, name, niche, config, active, created_at) on clients to authenticated; -- never the key hashes or Meta ids
grant select on sessions, leads, messages, bookings, ad_stats, members, jobs, invoices, receipt_counters, wa_charges, client_users, kalpa_admins to authenticated;
drop policy if exists team_read on clients;
create policy team_read on clients for select to authenticated using (client_role(id) is not null);
do $$ declare t text; begin
  foreach t in array array['sessions','leads','messages','bookings'] loop       -- inbox + calendar: owner, staff, admin
    execute format('drop policy if exists team_read on %I', t);
    execute format('create policy team_read on %I for select to authenticated using (client_role(client_id) is not null)', t);
  end loop;
  foreach t in array array['ad_stats','members','jobs','invoices','receipt_counters','wa_charges'] loop -- billing, ads, members: owner + admin
    execute format('drop policy if exists owner_read on %I', t);
    execute format('create policy owner_read on %I for select to authenticated using (client_role(client_id) in (''owner'',''kalpa_admin''))', t);
  end loop;
end $$;
drop policy if exists team_read on client_users;
create policy team_read on client_users for select to authenticated
  using (user_id = auth.uid() or client_role(client_id) in ('owner','kalpa_admin'));
drop policy if exists self_read on kalpa_admins;
create policy self_read on kalpa_admins for select to authenticated using (user_id = auth.uid());
-- A132 admin console: one row per failure of a salon's bot (reminders, day close, WhatsApp replies), counted as
-- "errors today". Short error text only, never customer messages. Server (service_role) only; kept 30 days.
create table if not exists bot_errors (
  id        bigserial primary key,
  client_id uuid references clients(id) on delete cascade,
  fn        text not null check (length(fn) <= 40),
  detail    text check (length(detail) <= 160),
  at        timestamptz not null default now()
);
create index if not exists bot_errors_client_at on bot_errors (client_id, at desc);
alter table bot_errors enable row level security;
revoke all on bot_errors from anon, authenticated;
-- retention: bot_errors older than 30 days are deleted by core/functions/housekeeping.js (daily)
-- A134 owner app: one row per phone that turned on alerts (Web Push subscription). Server (service_role) only:
-- the endpoint + keys let anyone push to that phone, so no page or login can read them. Max 10 per salon (push.js).
create table if not exists push_subs (
  endpoint   text primary key check (endpoint like 'https://%' and length(endpoint) <= 1000),
  client_id  uuid not null references clients(id) on delete cascade,
  p256dh     text not null check (length(p256dh) between 80 and 100),
  auth       text not null check (length(auth) between 16 and 30),
  lang       text not null default 'te' check (lang in ('te','en')),
  created_at timestamptz not null default now()
);
create index if not exists push_subs_client on push_subs (client_id, created_at desc);
alter table push_subs enable row level security;
revoke all on push_subs from anon, authenticated;

-- A133 onboarding: the owner's form answers and progress (submitted → invited → tested → live), incl. the owner's
-- email and consent time. Server only (clients is never granted to anon/authenticated); the bot never reads it.
alter table clients add column if not exists onboarding jsonb;

-- A136 agent ↔ client activity feed. Each of a salon's agents (Social Team, growth, reviews…) gets its own key,
-- issued by a Kalpa admin and kept only as SHA-256 (plain key shown once). Agents write "did" rows (info) and
-- "ask" rows (pending); only the owner's tap moves an ask to approved/rejected, and only an approved ask can be
-- marked posted. Server functions use the service role; signed-in owners/staff may read their own salon's feed.
create table if not exists agent_keys (
  key_hash   text primary key check (key_hash ~ '^[0-9a-f]{64}$'),
  client_id  uuid not null references clients(id) on delete cascade,
  agent      text not null check (agent ~ '^[a-z][a-z0-9_-]{1,30}$'),
  created_at timestamptz not null default now(),
  revoked_at timestamptz
);
create index if not exists agent_keys_client on agent_keys (client_id, agent);
alter table agent_keys enable row level security;
revoke all on agent_keys from anon, authenticated;
create table if not exists client_activity (
  id         bigint generated always as identity primary key,
  client_id  uuid not null references clients(id) on delete cascade,
  agent      text not null check (agent ~ '^[a-z][a-z0-9_-]{1,30}$'),
  kind       text not null check (kind in ('did','ask')),
  ref        text check (ref is null or ref ~ '^[A-Za-z0-9_.:-]{1,80}$'),
  title      text not null check (length(title) between 1 and 140),
  body       text check (body is null or length(body) <= 1000),
  status     text not null check (status in ('info','pending','approved','rejected','posted','failed')),
  result     text check (result is null or length(result) <= 300),
  created_at timestamptz not null default now(),
  decided_at timestamptz,
  decided_by text check (decided_by is null or length(decided_by) <= 60),
  done_at    timestamptz,
  check ((kind = 'did') = (status = 'info')),
  unique (client_id, agent, ref)
);
create index if not exists client_activity_feed on client_activity (client_id, created_at desc);
alter table client_activity enable row level security;
revoke all on client_activity from anon, authenticated;
grant select on client_activity to authenticated;
drop policy if exists team_read on client_activity;
create policy team_read on client_activity for select to authenticated using (client_role(client_id) is not null);
-- Salon booking hardening (23 Dec 2026). Bookings with a length: start/end minutes (local wall clock, buffers included)
-- and the stylist, so a 2-hour keratin and a 30-minute cut can never overlap on one chair or one stylist.
alter table bookings add column if not exists start_min int check (start_min is null or start_min between 0 and 2880);
alter table bookings add column if not exists end_min int check (end_min is null or end_min between 1 and 2880);
alter table bookings add column if not exists staff text check (staff is null or length(staff) <= 60);
create or replace function book_interval(p_client uuid, p_contact text, p_name text, p_service text, p_date date, p_slot text,
                                         p_start int, p_end int, p_capacity int, p_staff text default null, p_source text default 'whatsapp',
                                         p_replaces_date date default null, p_replaces_slot text default null)
returns boolean language plpgsql security definer set search_path = public as $$
declare taken int;
begin
  if p_start is null or p_end is null or p_start < 0 or p_end <= p_start or p_end > 2880 then return false; end if;
  perform pg_advisory_xact_lock(hashtext(p_client::text || p_date::text || ':day')); -- same lock as book_slot
  if exists (select 1 from bookings where client_id = p_client and contact = p_contact and date_iso = p_date and slot = p_slot and status = 'confirmed') then
    return true; -- the same answer sent twice
  end if;
  if p_staff is not null and exists (select 1 from bookings where client_id = p_client and date_iso = p_date and status = 'confirmed' and staff = p_staff
       and start_min < p_end and p_start < end_min and not (p_replaces_date = p_date and p_replaces_slot = slot and contact = p_contact)) then
    return false; -- that stylist is busy
  end if;
  -- most bookings running at one moment inside [p_start, p_end): the peak, not a plain count (a 10:00 and an 11:00
  -- booking don't both block a 10:30 start when two chairs are free)
  with ov as (select coalesce(start_min, p_start) as s, coalesce(end_min, p_end) as e from bookings
               where client_id = p_client and date_iso = p_date and status = 'confirmed'
                 and not (p_replaces_date = p_date and p_replaces_slot = slot and contact = p_contact)
                 and ((start_min is null and slot = p_slot) or (start_min < p_end and p_start < end_min)))
  select coalesce(max((select count(*) from ov o where o.s <= pt.p and pt.p < o.e)), 0) into taken
    from (select p_start as p union select greatest(s, p_start) from ov) pt;
  if taken >= greatest(p_capacity, 1) then return false; end if;
  if p_replaces_date is not null then
    update bookings set status = 'rescheduled'
     where client_id = p_client and contact = p_contact and date_iso = p_replaces_date and slot = p_replaces_slot and status = 'confirmed';
  end if;
  insert into bookings (client_id, contact, name, service, date_iso, slot, status, source, start_min, end_min, staff)
  values (p_client, p_contact, p_name, p_service, p_date, p_slot, 'confirmed', p_source, p_start, p_end, p_staff);
  return true;
end $$;
revoke execute on function book_interval from public, anon, authenticated;

-- Consent record (WhatsApp Business policy: opt-in before business-initiated messages; DPDP s.6): one row per
-- grant or STOP, with the exact words the customer saw. Server only. The newest row per (client, contact, kind) wins.
create table if not exists consents (
  id         bigint generated always as identity primary key,
  client_id  uuid not null references clients(id) on delete cascade,
  contact    text not null check (length(contact) <= 64),
  kind       text not null check (kind in ('reminders','marketing')),
  status     text not null check (status in ('granted','revoked')),
  wording    text not null check (length(wording) between 1 and 600),
  source     text not null check (length(source) <= 40),
  at         timestamptz not null default now()
);
create index if not exists consents_latest on consents (client_id, contact, kind, at desc);
alter table consents enable row level security;
revoke all on consents from anon, authenticated;

-- Reminder results for the owner view: one row per reminder sent; Meta's delivery receipts move status forward and
-- the customer's Confirm / Reschedule / Cancel (tap or typed) sets action. ref = core/reminderflow.js ref().
create table if not exists reminder_log (
  id         bigint generated always as identity primary key,
  client_id  uuid not null references clients(id) on delete cascade,
  contact    text not null check (length(contact) <= 64),
  kind       text not null check (kind in ('day_before','two_hours')),
  date_iso   date not null,
  slot       text not null check (length(slot) <= 20),
  ref        text not null check (ref ~ '^[0-9a-f]{8}$'),
  wamid      text check (wamid is null or length(wamid) <= 200),
  status     text not null default 'sent' check (status in ('sent','delivered','read','failed')),
  status_at  timestamptz,
  action     text check (action in ('confirmed','rescheduled','cancelled')),
  acted_at   timestamptz,
  sent_at    timestamptz not null default now()
);
create index if not exists reminder_log_client on reminder_log (client_id, sent_at desc);
create index if not exists reminder_log_wamid on reminder_log (wamid);
create index if not exists reminder_log_ref on reminder_log (client_id, contact, ref);
alter table reminder_log enable row level security;
revoke all on reminder_log from anon, authenticated;
-- Data retention (DPDP Act 2023: keep only what you need): core/functions/housekeeping.js runs every day (netlify.toml)
-- and deletes messages > 180 days, bot_errors > 30 days, rate_hits > 1 day, processed > 30 days, wa_charges and
-- client_activity > 13 months, audit_log > 1 year. Its RETENTION list is the one source; housekeeping.test.js ties it
-- to the policy page (audit 17 Dec 2026: these deletes were only comments here, while the policy promised a daily clean-up).

-- Example client (edit, then run):
-- insert into clients (name, niche, phone_number_id, owner_whatsapp, config)
-- values ('Glow Studio', 'salon', '123456789012345', '919876543210',
--         '{"business":"Glow Studio","address":"Jubilee Hills","phone":"+91 98765 43210","review_link":"https://g.page/r/..."}');
-- select rotate_dashboard_token(id) from clients where name = 'Glow Studio';  -- shown once (only its hash is kept) → https://<site>/dashboard.html#key=<key>  (owner dashboard + inbox; the #key part never reaches a server)
-- Shared inbox for the same client: https://<site>/inbox.html#key=<dashboard_token>  (the #key part never reaches a server;
-- the page saves it on that phone and wipes it from the address bar). Optional config: "inbox_hold_hours" (default 12).

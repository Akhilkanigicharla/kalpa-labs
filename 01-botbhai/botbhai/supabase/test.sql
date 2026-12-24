-- BotBhai schema tests on a real Postgres 16 (run by test.sh). Every check raises on failure.
\set ON_ERROR_STOP 1
do $$
declare c uuid; r invoices; n text; ok boolean;
begin
  insert into clients (name, niche, owner_whatsapp) values ('Glow Studio', 'salon', '919000000000') returning id into c;

  -- A05: numbering per financial year (IST date passed in), padded to 3 digits
  r := create_invoice(c, '2026-10-16', '2026-10-23', 'Oct 2026', '{"name":"Glow Studio"}', '[{"desc":"Setup","qty":1,"rate_paise":299900}]', 299900);
  if r.number <> 'KL/26-27/001' then raise exception 'first number %', r.number; end if;
  if r.status <> 'due' or length(r.view_key) <> 32 then raise exception 'defaults % %', r.status, r.view_key; end if;
  r := create_invoice(c, '2027-03-31', null, null, '{}', '[]', 100);
  if r.number <> 'KL/26-27/002' then raise exception '31 Mar → %', r.number; end if;
  r := create_invoice(c, '2027-04-01', null, null, '{}', '[]', 100);
  if r.number <> 'KL/27-28/001' then raise exception '1 Apr → %', r.number; end if;
  r := create_invoice(c, '2027-01-15', null, null, '{}', '[]', 100);
  if r.number <> 'KL/26-27/003' then raise exception 'Jan → %', r.number; end if;

  -- constraints
  begin insert into invoices (client_id, number, bill_to, lines, total_paise) values (c, 'KL/26-27/999', '{}', '[]', 0); raise exception 'zero total accepted';
  exception when check_violation then null; end;
  begin insert into invoices (client_id, number, bill_to, lines, total_paise) values (c, 'INV-1', '{}', '[]', 5); raise exception 'bad number accepted';
  exception when check_violation then null; end;
  begin insert into invoices (client_id, number, bill_to, lines, total_paise) values (c, 'KL/26-27/001', '{}', '[]', 5); raise exception 'duplicate number accepted';
  exception when unique_violation then null; end;
  begin update invoices set status = 'refunded' where number = 'KL/26-27/001'; raise exception 'bad status accepted';
  exception when check_violation then null; end;
  begin delete from clients where id = c; raise exception 'client with invoices deleted';
  exception when foreign_key_violation then null; end;

  -- A04: inbox columns and checks
  insert into sessions (client_id, contact, state) values (c, '919812345678', '{}');
  select status = 'bot' into ok from sessions where contact = '919812345678'; if not ok then raise exception 'session default status'; end if;
  begin update sessions set status = 'snoozed'; raise exception 'bad session status accepted';
  exception when check_violation then null; end;
  insert into messages (client_id, contact, direction, body, author) values (c, '919812345678', 'out', 'hi', 'staff');
  insert into messages (client_id, contact, direction, body, author) values (c, '919812345678', 'out', 'AI-chosen reply', 'ai'); -- A87
  begin insert into messages (client_id, contact, direction, body, author) values (c, '919812345678', 'out', 'hi', 'robot'); raise exception 'bad author accepted';
  exception when check_violation then null; end;
  -- A287: cost meter rows, one per Meta message id
  insert into wa_charges (wamid, client_id, category, type, billable) values ('wamid.T1', c, 'marketing', 'regular', true);
  insert into wa_charges (wamid, client_id, category, billable) values ('wamid.T1', c, 'marketing', true) on conflict (wamid) do nothing;
  select count(*) = 1 into ok from wa_charges where wamid = 'wamid.T1'; if not ok then raise exception 'wa_charges dedupe'; end if;
  begin insert into wa_charges (wamid, client_id, category) values ('wamid.T2', c, 'spam'); raise exception 'bad category accepted';
  exception when check_violation then null; end;

  -- lock-down: every table has RLS (read policies only for A131 logins), and the browser roles can't call the server functions
  select string_agg(relname, ', ') into n from pg_class where relnamespace = 'public'::regnamespace and relkind = 'r' and not relrowsecurity;
  if n is not null then raise exception 'tables without RLS: %', n; end if;
  if has_function_privilege('anon', 'create_invoice(uuid,date,date,text,jsonb,jsonb,bigint)', 'execute')
     or has_function_privilege('authenticated', 'book_slot(uuid,text,text,text,date,text,integer,text,date,text)', 'execute')
  then raise exception 'browser roles can execute server-only functions'; end if;
end $$;
-- A51 (REA audit #8): Meta tokens live only in Supabase Vault; the server reads them through client_token() alone.
do $$
declare c uuid; c2 uuid;
begin
  insert into clients (name, niche) values ('Vault Salon', 'salon') returning id into c;
  insert into clients (name, niche) values ('Old Salon', 'salon') returning id into c2;
  perform set_client_token(c, 'meta_page', 'EAAG-page-1');
  perform set_client_token(c, 'meta_ads', 'EAAG-ads-1');
  if client_token(c, 'meta_page') is distinct from 'EAAG-page-1' or client_token(c, 'meta_ads') is distinct from 'EAAG-ads-1'
  then raise exception 'vault read back %', client_token(c, 'meta_page'); end if;
  perform set_client_token(c, 'meta_page', 'EAAG-page-2'); -- rotate: same secret row, new value
  if client_token(c, 'meta_page') <> 'EAAG-page-2' or (select count(*) from vault.secrets where name = 'client:' || c || ':meta_page') <> 1
  then raise exception 'rotation broke'; end if;
  if client_token(c2, 'meta_page') is not null then raise exception 'token leaked across clients'; end if;
  perform vault.create_secret('other-app-secret', 'client:' || c || ':smtp', 'not ours');
  if client_token(c, 'smtp') is not null then raise exception 'client_token reads secrets outside meta_page/meta_ads'; end if;
  perform set_client_token(c, 'meta_ads', null); -- clearing removes the secret
  if client_token(c, 'meta_ads') is not null then raise exception 'cleared token still readable'; end if;
  begin perform set_client_token(c, 'whatsapp', 'x'); raise exception 'unknown kind accepted'; exception when invalid_parameter_value then null; end;
  begin perform set_client_token(gen_random_uuid(), 'meta_page', 'x'); raise exception 'unknown client accepted'; exception when foreign_key_violation then null; end;

  -- no plain-text token anywhere outside the Vault
  if to_regclass('public.client_secrets') is not null then raise exception 'client_secrets table still exists'; end if;
  if exists (select 1 from information_schema.columns where table_schema = 'public' and column_name in ('meta_page_token', 'meta_ads_token'))
  then raise exception 'plain-text token column in public schema'; end if;
  if exists (select 1 from vault.secrets where secret like '%EAAG%') then raise exception 'vault row stores plain text'; end if;

  -- only the server (service_role) may read; nobody but the SQL editor may write
  if has_function_privilege('anon', 'client_token(uuid,text)', 'execute') or has_function_privilege('authenticated', 'client_token(uuid,text)', 'execute')
  then raise exception 'browser roles can read tokens'; end if;
  if not has_function_privilege('service_role', 'client_token(uuid,text)', 'execute') then raise exception 'server cannot read tokens'; end if;
  if has_function_privilege('service_role', 'set_client_token(uuid,text,text)', 'execute') or has_function_privilege('anon', 'set_client_token(uuid,text,text)', 'execute')
     or has_function_privilege('service_role', 'migrate_client_secrets()', 'execute')
  then raise exception 'token writer callable from the API'; end if;

  -- migration: an old plain-text client_secrets table moves into the Vault and is dropped
  create table client_secrets (client_id uuid primary key references clients(id) on delete cascade, meta_page_token text, meta_ads_token text);
  insert into client_secrets values (c2, 'OLD-page', 'OLD-ads');
  perform migrate_client_secrets();
  if client_token(c2, 'meta_page') <> 'OLD-page' or client_token(c2, 'meta_ads') <> 'OLD-ads' then raise exception 'migration lost tokens'; end if;
  if to_regclass('public.client_secrets') is not null then raise exception 'migration kept the plain table'; end if;

  -- deleting a client deletes its secrets
  delete from clients where id = c2;
  if exists (select 1 from vault.secrets where name like 'client:' || c2 || ':%') then raise exception 'orphan secrets after client delete'; end if;

  -- A221: audit log + key rotation. Old key stops, the log never holds a token, the log can't be edited.
  declare c3 uuid; k_old text; k_new text; ok2 boolean;
  begin
    insert into clients (name, niche) values ('Audit Salon', 'salon') returning id into c3;
    k_old := rotate_dashboard_token(c3);
    k_new := rotate_dashboard_token(c3);
    if k_new = k_old or length(k_new) <> 36 then raise exception 'rotation gave %', k_new; end if;
    if exists (select 1 from clients where dashboard_key_hash = encode(sha256(convert_to(k_old, 'UTF8')), 'hex')) then raise exception 'old key still works'; end if;
    update clients set active = false where id = c3;
    if (select count(distinct action) from audit_log where client_id = c3 and action in ('client_created','dashboard_key_rotated','active_changed')) <> 3 then
      raise exception 'audit rows: %', (select string_agg(action, ',') from audit_log where client_id = c3); end if;
    if exists (select 1 from audit_log where detail::text like '%' || k_old || '%' or detail::text like '%' || k_new || '%') then raise exception 'token in audit log'; end if;
    if not exists (select 1 from audit_log where action = 'invoice_created' and detail->>'number' = 'KL/26-27/001') then raise exception 'invoice not audited'; end if;
    ok2 := false; begin delete from audit_log where client_id = c3; exception when insufficient_privilege then ok2 := true; end;
    if not ok2 then raise exception 'audit log deletable'; end if;
    -- data retention: a row older than a year may go (housekeeping.js), a recent one still may not
    insert into audit_log (client_id, action, at) values (c3, 'old_row', now() - interval '13 months');
    delete from audit_log where client_id = c3 and action = 'old_row';
    if exists (select 1 from audit_log where client_id = c3 and action = 'old_row') then raise exception 'year-old audit row not deletable'; end if;
    ok2 := false; begin perform rotate_dashboard_token(gen_random_uuid()); exception when others then ok2 := true; end;
    if not ok2 then raise exception 'rotated a missing client'; end if;
    delete from clients where id = c3;
    if not exists (select 1 from audit_log where client_id = c3 and action = 'client_deleted') then raise exception 'delete not audited'; end if;
    set local role anon; ok2 := false;
    begin perform 1 from audit_log; exception when insufficient_privilege then ok2 := true; end;
    reset role;
    if not ok2 then raise exception 'anon can read the audit log'; end if;
    ok2 := false; set local role authenticated;
    begin perform rotate_dashboard_token(c); exception when insufficient_privilege then ok2 := true; end;
    reset role;
    if not ok2 then raise exception 'app role can rotate keys'; end if;
  end;
  -- A122: "Paid" numbers each shop's receipts once, in its own series; a second tap gets the same number back.
  declare c4 uuid; c5 uuid; b1 uuid; b2 uuid; bx uuid; r1 jsonb; r2 jsonb; r3 jsonb; ok3 boolean;
  begin
    insert into clients (name, niche) values ('Pay Salon', 'salon') returning id into c4;
    insert into clients (name, niche) values ('Other Salon', 'salon') returning id into c5;
    insert into bookings (client_id, contact, date_iso, slot) values (c4, '919800000001', '2026-12-08', '10:00 AM') returning id into b1;
    insert into bookings (client_id, contact, date_iso, slot) values (c4, '919800000002', '2026-12-08', '11:00 AM') returning id into b2;
    insert into bookings (client_id, contact, date_iso, slot, status) values (c4, '919800000003', '2026-12-08', '12:00 PM', 'cancelled') returning id into bx;
    r1 := mark_paid(c4, b1, 'cash', 25000, '2627');
    r2 := mark_paid(c4, b1, 'upi', 99900, '2627');
    if (r1->>'n')::int <> 1 or not (r1->>'fresh')::boolean then raise exception 'first paid: %', r1; end if;
    if (r2->>'n')::int <> 1 or (r2->>'fresh')::boolean or (r2->>'amount_paise')::bigint <> 25000 then raise exception 'second tap: %', r2; end if;
    r3 := mark_paid(c4, b2, 'upi', 60000, '2627');
    if (r3->>'n')::int <> 2 then raise exception 'serial +1: %', r3; end if;
    if (mark_paid(c5, b2, 'cash', 100, '2627'))->>'error' <> 'not_found' then raise exception 'other shop paid my booking'; end if;
    if (mark_paid(c4, bx, 'cash', 100, '2627'))->>'error' <> 'not_payable' then raise exception 'cancelled booking paid'; end if;
    if (mark_paid(c4, b2, 'card', 100, '2627'))->>'error' <> 'bad_input' then raise exception 'bad method accepted'; end if;
    if (select status from bookings where id = b1) <> 'completed' then raise exception 'paid booking not completed'; end if;
    if (select last from receipt_counters where client_id = c4 and fy = '2627') <> 2 then raise exception 'counter'; end if;
    if exists (select 1 from receipt_counters where client_id = c5) then raise exception 'other shop counter moved'; end if;
    ok3 := false; set local role authenticated;
    begin perform mark_paid(c4, b1, 'cash', 1, '2627'); exception when insufficient_privilege then ok3 := true; end;
    reset role;
    if not ok3 then raise exception 'app role can mark paid'; end if;
    delete from clients where id in (c4, c5);
  end;
end $$;
-- A131: owner / staff / Kalpa admin logins. One salon cannot read another's rows, staff cannot open billing, the dashboard
-- key is kept only as a hash and can be revoked, and every login and chat takeover lands in audit_log.
do $$
declare a uuid; b uuid; u_own uuid := gen_random_uuid(); u_staff uuid := gen_random_uuid(); u_other uuid := gen_random_uuid();
  u_admin uuid := gen_random_uuid(); u_none uuid := gen_random_uuid(); k text; n int; m int; ok boolean;
begin
  insert into auth.users (id) values (u_own), (u_staff), (u_other), (u_admin), (u_none);
  insert into clients (name, niche) values ('Role Salon A 💇‍♀️ <script>', 'salon') returning id into a;
  insert into clients (name, niche) values ('Role Salon B', 'salon') returning id into b;
  insert into client_users (client_id, user_id, role) values (a, u_own, 'owner'), (a, u_staff, 'staff'), (b, u_other, 'owner');
  insert into kalpa_admins (user_id) values (u_admin);
  insert into sessions (client_id, contact, state) values (a, '919811100001', '{}'), (b, '919811100002', '{}');
  insert into messages (client_id, contact, direction, body) values (a, '919811100001', 'in', 'hi A'), (b, '919811100002', 'in', 'hi B');
  insert into bookings (client_id, contact, date_iso, slot) values (a, '919811100001', '2029-06-02', '10:00 AM'), (b, '919811100002', '2029-06-02', '10:00 AM');
  insert into members (client_id, phone) values (a, '919811100001'), (b, '919811100002');
  perform create_invoice(a, '2029-06-01', null, null, '{}', '[]', 100);
  perform create_invoice(b, '2029-06-01', null, null, '{}', '[]', 100);

  -- hashed + revocable key: the plain key is never stored, only shown once by rotate_dashboard_token()
  k := rotate_dashboard_token(a);
  if (select dashboard_token from clients where id = a) is not null then raise exception 'plain dashboard key stored'; end if;
  if (select dashboard_key_hash from clients where id = a) is distinct from encode(sha256(convert_to(k, 'UTF8')), 'hex') then raise exception 'key hash wrong'; end if;
  if (select owner_code_hash from clients where id = a) is distinct from encode(sha256(convert_to(left(k, 8), 'UTF8')), 'hex') then raise exception 'owner code hash wrong'; end if;
  ok := false; begin update clients set dashboard_token = 'short key!' where id = a; exception when check_violation then ok := true; end;
  if not ok then raise exception 'bad key accepted'; end if;
  perform revoke_dashboard_key(a);
  if (select dashboard_key_hash is not null or owner_code_hash is not null from clients where id = a) then raise exception 'revoke left a key'; end if;
  if not exists (select 1 from audit_log where client_id = a and action = 'dashboard_key_revoked') then raise exception 'revoke not audited'; end if;

  -- owner of A: sees A only, including billing; never the key hashes
  perform set_config('request.jwt.claim.sub', u_own::text, true); set local role authenticated;
  select count(*) into n from clients; if n <> 1 or (select id from clients) <> a then raise exception 'owner sees % clients', n; end if;
  if (select count(*) from sessions) <> 1 or (select count(*) from messages where client_id = b) <> 0 then raise exception 'owner sees other salon chats'; end if;
  if (select count(*) from invoices) <> 1 or (select count(*) from members) <> 1 then raise exception 'owner billing/members view wrong'; end if;
  if (select count(*) from client_users) <> 2 then raise exception 'owner should see own team (2)'; end if;
  ok := false; begin perform dashboard_key_hash from clients; exception when insufficient_privilege then ok := true; end;
  if not ok then raise exception 'owner can read key hashes'; end if;
  ok := false; begin update sessions set notes = 'x' where client_id = a; exception when insufficient_privilege then ok := true; end;
  if not ok then raise exception 'browser login can write directly'; end if;
  ok := false; begin perform revoke_dashboard_key(a); exception when insufficient_privilege then ok := true; end;
  if not ok then raise exception 'owner can call revoke_dashboard_key'; end if;
  ok := false; begin perform 1 from bot_errors; exception when insufficient_privilege then ok := true; end;
  if not ok then raise exception 'owner can read bot_errors (A132: server only)'; end if;
  ok := false; begin perform 1 from push_subs; exception when insufficient_privilege then ok := true; end;
  if not ok then raise exception 'owner can read push_subs (A134: server only)'; end if;
  reset role;

  -- staff of A: inbox + calendar of A, no billing, no members, only their own team row
  perform set_config('request.jwt.claim.sub', u_staff::text, true); set local role authenticated;
  if (select count(*) from sessions) <> 1 or (select count(*) from bookings) <> 1 or (select count(*) from messages) <> 1 then raise exception 'staff inbox view wrong'; end if;
  if (select count(*) from invoices) + (select count(*) from receipt_counters) + (select count(*) from wa_charges) + (select count(*) from members) <> 0 then
    raise exception 'staff can open billing or members'; end if;
  if (select count(*) from client_users) <> 1 then raise exception 'staff sees the team list'; end if;
  reset role;

  -- owner of B: B only, nothing of A
  perform set_config('request.jwt.claim.sub', u_other::text, true); set local role authenticated;
  select count(*) into n from sessions where client_id = a; select count(*) into m from invoices where client_id = a;
  if n + m + (select count(*) from bookings where client_id = a) + (select count(*) from clients where id = a) <> 0 then raise exception 'salon B reads salon A'; end if;
  if (select count(*) from sessions) <> 1 then raise exception 'owner B sees % chats', (select count(*) from sessions); end if;
  reset role;

  -- Kalpa admin: read-only view of both; a signed-in stranger and anon see nothing
  perform set_config('request.jwt.claim.sub', u_admin::text, true); set local role authenticated;
  if (select count(*) from invoices where client_id in (a, b)) <> 2 or (select count(*) from sessions where client_id in (a, b)) <> 2 then raise exception 'admin view wrong'; end if;
  ok := false; begin delete from bookings where client_id = a; exception when insufficient_privilege then ok := true; end;
  if not ok then raise exception 'admin can delete rows'; end if;
  reset role;
  perform set_config('request.jwt.claim.sub', u_none::text, true); set local role authenticated;
  if (select count(*) from clients) + (select count(*) from sessions) + (select count(*) from kalpa_admins) <> 0 then raise exception 'stranger sees rows'; end if;
  reset role;
  perform set_config('request.jwt.claim.sub', '', true); set local role anon;
  ok := false; begin perform 1 from sessions; exception when insufficient_privilege then ok := true; end;
  reset role;
  if not ok then raise exception 'anon can read sessions'; end if;

  -- every sign-in (one auth.sessions row each) is logged per salon; a stranger's sign-in names no salon
  insert into auth.sessions (user_id) values (u_own), (u_admin), (u_none);
  if (select count(*) from audit_log where action = 'login' and client_id = a and detail->>'user' = u_own::text and detail->>'role' = 'owner') <> 1 then raise exception 'owner login not logged'; end if;
  if (select count(*) from audit_log where action = 'login' and client_id is null and detail->>'role' = 'kalpa_admin' and detail->>'user' = u_admin::text) <> 1 then raise exception 'admin login not logged'; end if;
  if exists (select 1 from audit_log where action = 'login' and detail->>'user' = u_none::text and client_id is not null) then raise exception 'stranger tied to a salon'; end if;

  -- every takeover and hand-back is logged with who did it, never the customer's number
  perform set_config('request.jwt.claim.sub', u_staff::text, true);
  update sessions set status = 'human', assigned_to = 'Lakshmi' where client_id = a;
  update sessions set notes = 'called back' where client_id = a;           -- not a status change: no row
  update sessions set status = 'bot', assigned_to = null where client_id = a;
  if (select string_agg(action, ',' order by id) from audit_log where client_id = a and action in ('takeover','handback')) is distinct from 'takeover,handback' then
    raise exception 'takeover log: %', (select string_agg(action, ',' order by id) from audit_log where client_id = a and action in ('takeover','handback')); end if;
  if (select detail->>'user' from audit_log where client_id = a and action = 'takeover') is distinct from u_staff::text then raise exception 'takeover without who'; end if;
  if exists (select 1 from audit_log where detail::text like '%919811100001%') then raise exception 'customer number in audit log'; end if;
  perform set_config('request.jwt.claim.sub', '', true);
end $$;
-- A132: bot_errors keeps only short text and goes away with its salon
do $$ declare c uuid; ok boolean := false; begin
  insert into clients (name, niche) values ('Err Salon', 'salon') returning id into c;
  insert into bot_errors (client_id, fn, detail) values (c, 'reminders', 'Meta 400');
  begin insert into bot_errors (client_id, fn, detail) values (c, 'x', repeat('y', 161)); exception when check_violation then ok := true; end;
  if not ok then raise exception 'bot_errors took a long detail'; end if;
  if (select at from bot_errors where client_id = c) is null then raise exception 'bot_errors.at not filled'; end if;
  delete from clients where id = c;
  if exists (select 1 from bot_errors where client_id = c) then raise exception 'bot_errors outlived its salon'; end if;
end $$;
-- book_slot: the same customer's last answer sent twice books once, keeps "true", and never takes a second chair
do $$ declare c uuid; begin
  insert into clients (name, niche) values ('Twice Salon', 'salon') returning id into c;
  if not book_slot(c, '919811100009', 'Asha', 'Facial', '2029-07-01', '4:00 PM', 2) then raise exception 'first booking refused'; end if;
  if not book_slot(c, '919811100009', 'Asha', 'Facial', '2029-07-01', '4:00 PM', 2) then raise exception 'repeat answer refused'; end if;
  if (select count(*) from bookings where client_id = c and status = 'confirmed') <> 1 then raise exception 'repeat answer took a second chair'; end if;
  if not book_slot(c, '919811100010', 'Ravi', 'Facial', '2029-07-01', '4:00 PM', 2) then raise exception 'second chair not free for another customer'; end if;
  if book_slot(c, '919811100011', 'Kiran', 'Facial', '2029-07-01', '4:00 PM', 2) then raise exception 'capacity ignored'; end if;
  delete from clients where id = c;
end $$;
select 'schema checks passed';
-- Salon booking hardening: book_interval blocks overlapping minutes (capacity peak + one stylist), consents, reminder_log
do $$
declare c uuid; ok boolean;
begin
  insert into clients (name, niche) values ('Interval Salon', 'salon') returning id into c;
  -- 1 chair: a 10:00–12:00 keratin blocks an 11:00 cut, not a 12:00 one
  if not book_interval(c, '91981110001', 'Asha', 'Keratin', '2029-08-01', '10:00 AM', 600, 720, 1) then raise exception 'keratin refused'; end if;
  if book_interval(c, '91981110002', 'Ravi', 'Haircut', '2029-08-01', '11:00 AM', 660, 690, 1) then raise exception 'overlap on one chair accepted'; end if;
  if not book_interval(c, '91981110002', 'Ravi', 'Haircut', '2029-08-01', '12:00 PM', 720, 750, 1) then raise exception 'back-to-back refused'; end if;
  if not book_interval(c, '91981110002', 'Ravi', 'Haircut', '2029-08-01', '12:00 PM', 720, 750, 1) then raise exception 'repeat answer refused'; end if;
  -- 2 chairs: 10:00–11:00 and 11:00–12:00 leave room for 10:30–11:30 (peak 2 only with the new one); a third at 10:30 is refused
  if not book_interval(c, '91981110003', 'A', 'Cut', '2029-08-02', '10:00 AM', 600, 660, 2) then raise exception 'p1'; end if;
  if not book_interval(c, '91981110004', 'B', 'Cut', '2029-08-02', '11:00 AM', 660, 720, 2) then raise exception 'p2'; end if;
  if not book_interval(c, '91981110005', 'C', 'Cut', '2029-08-02', '10:30 AM', 630, 690, 2) then raise exception 'peak treated as count'; end if;
  if book_interval(c, '91981110006', 'D', 'Cut', '2029-08-02', '10:45 AM', 645, 675, 2) then raise exception 'third chair at 10:45'; end if;
  -- one stylist can't take two at once even with free chairs; another stylist can
  if not book_interval(c, '91981110007', 'E', 'Cut', '2029-08-03', '4:00 PM', 960, 1000, 5, 'Ravi') then raise exception 's1'; end if;
  if book_interval(c, '91981110008', 'F', 'Cut', '2029-08-03', '4:30 PM', 990, 1020, 5, 'Ravi') then raise exception 'stylist double-booked'; end if;
  if not book_interval(c, '91981110008', 'F', 'Cut', '2029-08-03', '4:30 PM', 990, 1020, 5, 'Sita') then raise exception 'other stylist refused'; end if;
  -- reschedule moves the old booking out of the way (its minutes are free again)
  if not book_interval(c, '91981110001', 'Asha', 'Keratin', '2029-08-01', '1:00 PM', 780, 900, 1, null, 'whatsapp', '2029-08-01', '10:00 AM') then raise exception 'reschedule refused'; end if;
  select status = 'rescheduled' into ok from bookings where client_id = c and contact = '91981110001' and slot = '10:00 AM'; if not ok then raise exception 'old booking not moved'; end if;
  if not book_interval(c, '91981110009', 'G', 'Cut', '2029-08-01', '10:30 AM', 630, 660, 1) then raise exception 'freed minutes not for sale'; end if;
  if book_interval(c, '9198', 'X', 'Cut', '2029-08-04', '9:00 AM', 700, 600, 1) then raise exception 'end before start accepted'; end if;
  -- consents + reminder_log constraints
  insert into consents (client_id, contact, kind, status, wording, source) values (c, '91981110001', 'reminders', 'granted', 'We will send 2 reminders. Reply STOP.', 'whatsapp_booking');
  begin insert into consents (client_id, contact, kind, status, wording, source) values (c, '9', 'spam', 'granted', 'x', 'y'); raise exception 'bad consent kind accepted';
  exception when check_violation then null; end;
  insert into reminder_log (client_id, contact, kind, date_iso, slot, ref, wamid) values (c, '91981110001', 'day_before', '2029-08-01', '1:00 PM', 'a1b2c3d4', 'wamid.R1');
  begin insert into reminder_log (client_id, contact, kind, date_iso, slot, ref) values (c, '9', 'day_before', '2029-08-01', '1:00 PM', 'NOT-HEX!'); raise exception 'bad ref accepted';
  exception when check_violation then null; end;
  if has_function_privilege('anon', 'book_interval(uuid,text,text,text,date,text,integer,integer,integer,text,text,date,text)', 'execute') then
    raise exception 'browser roles can execute book_interval'; end if;
end $$;
select 'salon booking checks passed';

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

  -- lock-down: every table has RLS, no policies, and the browser roles can't call the server functions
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
    insert into clients (name, niche) values ('Audit Salon', 'salon') returning id, dashboard_token into c3, k_old;
    k_new := rotate_dashboard_token(c3);
    if k_new = k_old or length(k_new) <> 36 then raise exception 'rotation gave %', k_new; end if;
    if exists (select 1 from clients where dashboard_token = k_old) then raise exception 'old key still works'; end if;
    update clients set active = false where id = c3;
    if (select count(*) from audit_log where client_id = c3 and action in ('client_created','dashboard_key_rotated','active_changed')) <> 3 then
      raise exception 'audit rows: %', (select string_agg(action, ',') from audit_log where client_id = c3); end if;
    if exists (select 1 from audit_log where detail::text like '%' || k_old || '%' or detail::text like '%' || k_new || '%') then raise exception 'token in audit log'; end if;
    if not exists (select 1 from audit_log where action = 'invoice_created' and detail->>'number' = 'KL/26-27/001') then raise exception 'invoice not audited'; end if;
    ok2 := false; begin delete from audit_log where client_id = c3; exception when insufficient_privilege then ok2 := true; end;
    if not ok2 then raise exception 'audit log deletable'; end if;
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
select 'schema checks passed';

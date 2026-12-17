-- RLS + numbering tests. Runs as the table owner first (setup), then as `authenticated` users A and B.
\set ON_ERROR_STOP on
insert into auth.users values ('00000000-0000-0000-0000-00000000000a'), ('00000000-0000-0000-0000-00000000000b');
insert into public.technicians (id, name, phone) values
  ('00000000-0000-0000-0000-00000000000a', 'Ravi', '9000022222'),
  ('00000000-0000-0000-0000-00000000000b', 'Imran', '9000044444');

set role authenticated;
-- ---- technician A
select set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000000a', false);
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000a","phone":"919000022222"}', false);  -- verified login phone
insert into public.customers (name, phone) values ('Sita Devi', '9848012345');
insert into public.job_cards (customer_id, appliance, issues, parts)
  select id, 'split_ac', '{gas_leak}', '[{"desc":"Gas refill","rate":2500}]' from public.customers where phone = '9848012345';
do $$ declare n1 text; n2 text; n3 text; begin
  n1 := public.next_invoice_no('2026-10-13'); n2 := public.next_invoice_no('2027-03-31'); n3 := public.next_invoice_no('2027-04-01');
  assert n1 = 'JC/26-27/0001', n1; assert n2 = 'JC/26-27/0002', n2; assert n3 = 'JC/27-28/0001', n3;
  insert into public.invoices (number, fy, kind, lines, taxable_paise, payable_paise) values (n1, '26-27', 'unregistered', '[{"desc":"Gas refill"}]', 250000, 250000);
end $$;
-- unregistered invoices may not carry GST
do $$ begin
  begin insert into public.invoices (number, fy, kind, lines, taxable_paise, cgst_paise, payable_paise) values ('JC/26-27/0009', '26-27', 'unregistered', '[{}]', 100, 9, 109);
        raise exception 'GST on an unregistered bill was accepted';
  exception when check_violation then null; end;
  begin insert into public.invoices (number, fy, kind, lines, taxable_paise, payable_paise) values ('JC/26-27/0001', '26-27', 'unregistered', '[{}]', 1, 1);
        raise exception 'duplicate invoice number accepted';
  exception when unique_violation then null; end;
  begin insert into public.invoices (number, fy, kind, lines, taxable_paise, payable_paise) values ('JOBCARD/2026-27/1', '26-27', 'unregistered', '[{}]', 1, 1);
        raise exception '17-character number accepted';
  exception when check_violation then null; end;
end $$;

-- ---- audit fixes (REA, 16 Oct 2026): A cannot self-upgrade, invoices are permanent except "paid"
do $$ declare c int; begin
  begin update public.technicians set plan = 'pro'; raise exception 'self-upgrade to pro accepted';
  exception when insufficient_privilege then null; end;
  update public.technicians set business_name = 'Ravi Cooling'; get diagnostics c = row_count; assert c = 1, 'profile edit blocked';
  update public.invoices set paid = true; get diagnostics c = row_count; assert c = 1, 'marking paid blocked';
  begin update public.invoices set payable_paise = 1; raise exception 'invoice amount edited after issue';
  exception when insufficient_privilege then null; end;
  begin delete from public.invoices; raise exception 'invoice deleted';
  exception when insufficient_privilege then null; end;
end $$;

-- ---- technician B sees nothing of A's and cannot write into A's account
select set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000000b', false);
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000b","phone":"919000044444"}', false);
do $$ declare c int; a_customer uuid; begin
  select count(*) into c from public.customers; assert c = 0, 'B can see A''s customers';
  select count(*) into c from public.job_cards; assert c = 0, 'B can see A''s job cards';
  select count(*) into c from public.invoices;  assert c = 0, 'B can see A''s invoices';
  select count(*) into c from public.technicians; assert c = 1, 'B sees other profiles';
  select count(*) into c from public.invoice_counters; assert c = 0, 'B sees A''s counters';
  assert public.next_invoice_no('2026-10-13') = 'JC/26-27/0001', 'B''s series is not separate';
  begin insert into public.customers (technician_id, name) values ('00000000-0000-0000-0000-00000000000a', 'spoof');
        raise exception 'B wrote a row into A''s account';
  exception when insufficient_privilege then null; end;
  update public.job_cards set status = 'cancelled'; get diagnostics c = row_count; assert c = 0, 'B updated A''s job card';
  begin delete from public.invoices; raise exception 'B deleted an invoice';
  exception when insufficient_privilege then null; end;   -- nobody can delete invoices (GST), so B can't either
  begin insert into public.invoice_counters values ('00000000-0000-0000-0000-00000000000b', '26-27', 100);
        raise exception 'B wrote its own counter directly';
  exception when insufficient_privilege then null; end;
end $$;
-- B cannot attach A's customer to B's job card (customer id guessed)
reset role;
create temp table a_cust as select id from public.customers where phone = '9848012345';
grant select on a_cust to authenticated;
set role authenticated;
do $$ begin
  begin insert into public.job_cards (customer_id, appliance) select id, 'ac' from a_cust;
        raise exception 'B linked A''s customer';
  exception when raise_exception then if sqlerrm like 'B linked%' then raise; end if; end;
end $$;

-- B cannot point an invoice at A's job card, nor an AMC at A's customer
reset role;
create temp table a_job as select id from public.job_cards limit 1;
grant select on a_job to authenticated;
set role authenticated;
select set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000000b', false);
do $$ begin
  begin insert into public.invoices (job_card_id, number, fy, kind, lines, taxable_paise, payable_paise) select id, 'JC/26-27/0050', '26-27', 'unregistered', '[{}]', 1, 1 from a_job;
        raise exception 'B billed A''s job card';
  exception when raise_exception then if sqlerrm like 'B billed%' then raise; end if; end;
  begin insert into public.amc_contracts (customer_id, starts_on, ends_on, price_paise) select id, '2026-11-01', '2027-11-01', 100 from a_cust;
        raise exception 'B made an AMC for A''s customer';
  exception when raise_exception then if sqlerrm like 'B made%' then raise; end if; end;
  begin insert into public.technicians (id, name, phone, plan) values ('00000000-0000-0000-0000-00000000000c', 'X', '9000055555', 'pro');
        raise exception 'new profile created as pro';
  exception when insufficient_privilege then null; end;
end $$;

-- ---- no signed-in user: nothing visible, no numbers
select set_config('request.jwt.claim.sub', '', false);
do $$ declare c int; begin
  select count(*) into c from public.job_cards; assert c = 0;
  begin perform public.next_invoice_no(); raise exception 'anonymous got an invoice number';
  exception when raise_exception then if sqlerrm like 'anonymous%' then raise; end if; end;
end $$;
-- ---- bot-only tables and functions (A35): closed to the app, open to the server
set role authenticated;
select set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000000a', false);
do $$ begin
  begin perform public.next_invoice_no_for('00000000-0000-0000-0000-00000000000b'); raise exception 'app took another technician''s number';
  exception when insufficient_privilege then null; end;
  begin perform public.add_usage('00000000-0000-0000-0000-00000000000a', -999); raise exception 'app reset its own meter';
  exception when insufficient_privilege then null; end;
  begin perform count(*) from public.bot_sessions; raise exception 'app read bot sessions';
  exception when insufficient_privilege then null; end;
  begin insert into public.reminder_sends values ('00000000-0000-0000-0000-00000000000a', current_date, 5); raise exception 'app wrote reminder log';
  exception when insufficient_privilege then null; end;
end $$;
reset role;
set role service_role;
do $$ declare n text; s int; begin
  n := public.next_invoice_no_for('00000000-0000-0000-0000-00000000000b', '2026-10-13');
  assert n like 'JC/26-27/%', n;
  s := public.add_usage('00000000-0000-0000-0000-00000000000b', 40);
  s := public.add_usage('00000000-0000-0000-0000-00000000000b', 50); assert s = 90, s::text;
  insert into public.wa_processed (id) values ('wamid.1');
  begin insert into public.wa_processed (id) values ('wamid.1'); raise exception 'duplicate message id accepted';
  exception when unique_violation then null; end;
end $$;
reset role;
-- ---- security hardening (migrations/0001_security.sql, 12 Nov 2026)
-- mass assignment on invoices: GST kind, number/fy and totals are checked by the database, not trusted from the app
set role authenticated;
select set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000000a', false);
do $$ declare cust uuid; c int; begin
  begin insert into public.invoices (number, fy, kind, lines, taxable_paise, payable_paise) values ('JC/26-27/0101', '26-27', 'regular', '[{}]', 100, 100);
        raise exception 'unregistered technician issued a GST (regular) bill';
  exception when check_violation then if sqlerrm not like '%GST registration%' then raise; end if; end;
  begin insert into public.invoices (number, fy, kind, lines, taxable_paise, payable_paise) values ('JC/25-26/0102', '26-27', 'unregistered', '[{}]', 100, 100);
        raise exception 'number from another financial year accepted';
  exception when check_violation then null; end;
  begin insert into public.invoices (number, fy, kind, lines, taxable_paise, payable_paise) values ('INV-0103', '26-27', 'unregistered', '[{}]', 100, 100);
        raise exception 'non-JC number accepted';
  exception when check_violation then null; end;
  begin insert into public.invoices (number, fy, kind, lines, taxable_paise, payable_paise) values ('JC/26-27/0104', '26-27', 'unregistered', '[{}]', 100, 99900);
        raise exception 'payable that is not taxable + GST accepted';
  exception when check_violation then null; end;
  insert into public.invoices (number, fy, kind, lines, taxable_paise, payable_paise) values ('JC/26-27/0105', '26-27', 'unregistered', '[{}]', 12345, 12300); -- 45 paise round-off is fine
  -- a technician can't delete his own profile (it would take his GST invoices with it)
  begin delete from public.technicians; raise exception 'technician deleted his profile and invoices';
  exception when insufficient_privilege then null; end;
  -- a billed customer can't be deleted (the bill would lose its buyer)
  select id into cust from public.customers where phone = '9848012345';
  insert into public.invoices (customer_id, number, fy, kind, lines, taxable_paise, payable_paise) values (cust, 'JC/26-27/0106', '26-27', 'unregistered', '[{}]', 500, 500);
  begin delete from public.customers where id = cust; raise exception 'billed customer deleted';
  exception when foreign_key_violation then null; end;
  -- audit: A reads his own trail, can't erase it
  select count(*) into c from public.audit_log where table_name = 'invoices' and action = 'INSERT'; assert c >= 3, 'invoice inserts audited: ' || c;
  update public.invoices set paid = true where number = 'JC/26-27/0106';
  assert exists (select 1 from public.audit_log where action = 'UPDATE' and changes ? 'paid'), 'marking paid not audited';
  begin delete from public.audit_log; raise exception 'audit log erased';
  exception when insufficient_privilege then null; end;
end $$;
select set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000000b', false);
do $$ declare c int; begin select count(*) into c from public.audit_log; assert c = 0, 'B sees A''s audit trail'; end $$;
reset role;
-- the server's plan change is audited; anon has no table or function access; every function has a fixed search_path
set role service_role;
update public.technicians set plan = 'pro' where id = '00000000-0000-0000-0000-00000000000b';
reset role;
do $$ declare n text; begin
  assert exists (select 1 from public.audit_log where table_name = 'technicians' and changes -> 'plan' ->> 'new' = 'pro'), 'plan change not audited';
  select string_agg(table_name || ':' || privilege_type, ', ') into n from information_schema.role_table_grants where table_schema = 'public' and grantee = 'anon';
  if n is not null then raise exception 'anon still has table grants: %', n; end if;
  if has_function_privilege('anon', 'public.next_invoice_no(date)', 'execute') then raise exception 'anon can take invoice numbers'; end if;
  select string_agg(p.proname, ', ') into n from pg_proc p where p.pronamespace = 'public'::regnamespace and p.prolang <> 13 -- skip C (extension) functions
    and p.proname in ('fy_of','next_invoice_no','next_invoice_no_for','add_usage','same_owner_check','invoice_owner_check','plan_guard','invoice_integrity','audit_row','audit_append_only','verified_phone','save_job_and_invoice','stamp_opt_in')
    and not exists (select 1 from unnest(coalesce(p.proconfig, '{}')) c where c like 'search_path=%');
  if n is not null then raise exception 'functions without a fixed search_path: %', n; end if;
end $$;
-- ---- independent audit 17 Dec 2026, Fix 1 (migrations/0002_phone_owner.sql): nobody can take another technician's number
reset role;
insert into auth.users values ('00000000-0000-0000-0000-00000000000c'), ('00000000-0000-0000-0000-00000000000d'), ('00000000-0000-0000-0000-00000000000e');
set role authenticated;
-- the attacker signs in with his own phone and types the victim's (A's) number: the row keeps the login phone
select set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000000c', false);
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000c","phone":"919000099999"}', false);
do $$ declare p text; c int; begin
  insert into public.technicians (id, name, phone) values ('00000000-0000-0000-0000-00000000000c', 'Attacker', '9000022222');
  select phone into p from public.technicians; assert p = '9000099999', 'insert kept a typed number: ' || p;
  update public.technicians set phone = '9000022222'; select phone into p from public.technicians;
  assert p = '9000099999', 'update moved the account to a typed number: ' || p;
end $$;
-- a second account whose login phone is already taken is refused, and an account with no verified phone can't be made
select set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000000d', false);
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000d","phone":"919000022222"}', false);
do $$ begin
  begin insert into public.technicians (id, name, phone) values ('00000000-0000-0000-0000-00000000000d', 'Twin', '9000022222');
        raise exception 'two accounts on one phone';
  exception when unique_violation then null; end;
end $$;
select set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000000e', false);
select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-00000000000e"}', false);
do $$ begin
  begin insert into public.technicians (id, name, phone) values ('00000000-0000-0000-0000-00000000000e', 'NoPhone', '9000077777');
        raise exception 'profile made without a verified phone';
  exception when insufficient_privilege then null; end;
end $$;
reset role;
do $$ declare c int; begin
  select count(*) into c from public.technicians where phone = '9000022222'; assert c = 1, 'the victim''s number is on ' || c || ' accounts';
end $$;

-- ---- Fix 6 (migrations/0003_save_bill.sql): the bot's save is one transaction
set role authenticated;
select set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000000a', false);
do $$ begin
  begin perform public.save_job_and_invoice('00000000-0000-0000-0000-00000000000a', '{}', '{}', '{}'); raise exception 'app called the bot''s save';
  exception when insufficient_privilege then null; end;
end $$;
reset role;
set role service_role;
do $$ declare r jsonb; r2 jsonb; jobs int; seq int; custs int; inv record;
  bill jsonb := '{"kind":"unregistered","lines":[{"desc":"Gas refill","qty":1,"rate":2500}],"taxable_paise":250000,"payable_paise":250000}';
begin
  select count(*) into custs from public.customers where technician_id = '00000000-0000-0000-0000-00000000000a';
  -- repeat customer (A's Sita, same phone): the same row is reused and the saved name survives a blank one
  r := public.save_job_and_invoice('00000000-0000-0000-0000-00000000000a', '{"phone":"9848012345","area":"Ameerpet"}',
       '{"appliance":"split_ac","issues":["gas_leak"],"parts":[{"desc":"Gas refill","qty":1,"rate":2500}],"capacity_tons":1.5}', bill, '2026-10-20');
  assert (select count(*) from public.customers where technician_id = '00000000-0000-0000-0000-00000000000a') = custs, 'repeat customer made a second row';
  assert (select name from public.customers where id = (r ->> 'customer_id')::uuid) = 'Sita Devi', 'blank name wiped the saved one';
  select * into inv from public.invoices where id = (r ->> 'invoice_id')::uuid;
  assert inv.number = r ->> 'number' and inv.job_card_id = (r ->> 'job_card_id')::uuid and inv.payable_paise = 250000, 'invoice not linked';
  -- a bill the database refuses (payable is not taxable + GST) leaves NO job card and NO used number behind
  select count(*) into jobs from public.job_cards; select last_seq into seq from public.invoice_counters where technician_id = '00000000-0000-0000-0000-00000000000a' and fy = '26-27';
  begin
    perform public.save_job_and_invoice('00000000-0000-0000-0000-00000000000a', '{"phone":"9000033333","name":"Hari"}', '{"parts":[{"desc":"x","rate":1}]}',
      '{"kind":"unregistered","lines":[{"desc":"x"}],"taxable_paise":100,"payable_paise":99900}', '2026-10-20');
    raise exception 'bad bill saved';
  exception when check_violation then null; end;
  assert (select count(*) from public.job_cards) = jobs, 'half-saved job card left behind';
  assert (select last_seq from public.invoice_counters where technician_id = '00000000-0000-0000-0000-00000000000a' and fy = '26-27') = seq, 'invoice number used by a failed bill (GST gap)';
  assert not exists (select 1 from public.customers where phone = '9000033333' and technician_id = '00000000-0000-0000-0000-00000000000a'), 'customer left by a failed bill';
  -- the next good bill takes the very next number
  r2 := public.save_job_and_invoice('00000000-0000-0000-0000-00000000000a', '{"name":"Walk-in"}', '{"parts":[{"desc":"x","rate":5}]}',
       '{"kind":"unregistered","lines":[{"desc":"x"}],"taxable_paise":500,"payable_paise":500}', '2026-10-20');
  assert split_part(r2 ->> 'number', '/', 3)::int = split_part(r ->> 'number', '/', 3)::int + 1, 'series has a gap: ' || (r ->> 'number') || ' then ' || (r2 ->> 'number');
end $$;
reset role;

-- ---- check 123 + 74 (migrations/0004_voice_bucket.sql): private voice bucket, dated opt-in
do $$ begin assert (select not public from storage.buckets where id = 'voice'), 'voice bucket missing or public'; end $$;
set role authenticated;
select set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000000a', false);
do $$ declare c int; t timestamptz; begin
  insert into storage.objects (bucket_id, name) values ('voice', '00000000-0000-0000-0000-00000000000a/job1.wav');
  begin insert into storage.objects (bucket_id, name) values ('voice', '00000000-0000-0000-0000-00000000000b/job1.wav');
        raise exception 'A wrote into B''s voice folder';
  exception when insufficient_privilege then null; end;
  update public.customers set opted_in_whatsapp = true, opted_in_at = '2020-01-01' where phone = '9848012345';
  select opted_in_at into t from public.customers where phone = '9848012345';
  assert t > now() - interval '1 minute', 'opt-in not stamped by the database (or back-dated)';
  update public.customers set opted_in_whatsapp = false where phone = '9848012345';
  assert (select opted_in_at from public.customers where phone = '9848012345') is null, 'opt-out kept the consent date';
end $$;
select set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000000b', false);
do $$ declare c int; begin select count(*) into c from storage.objects; assert c = 0, 'B sees A''s voice notes'; end $$;
reset role;
select 'ALL JOBCARD SCHEMA TESTS PASSED' as result;

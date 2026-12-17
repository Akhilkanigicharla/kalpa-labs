-- A203: free X-ray intake rows (company, work email, usage export + consent time).
-- Only the service role (the intake function) reads or writes: RLS on, no policies for anon/authenticated.
-- Rows carry delete_after = upload time + 14 days (intake.js KEEP_DAYS); purge_xray_intake() deletes them, run every hour
-- by pg_cron inside the database (below), so the promise never depends on the n8n flow being on.
-- (Was 0003_xray_intake.sql; renamed 17 Dec 2026 so no two migrations share a number. Safe to re-apply.)
create table if not exists xray_intake (
  id            uuid primary key default gen_random_uuid(),
  company       text not null check (char_length(company) between 2 and 120),
  email         text not null check (char_length(email) <= 254),
  filename      text not null,
  bytes         integer not null check (bytes between 1 and 5242880),
  sha256        text not null check (sha256 ~ '^[0-9a-f]{64}$'),
  export_text   text not null,
  consent_at    timestamptz not null,
  delete_after  timestamptz not null,
  created_at    timestamptz not null default now()
);
alter table xray_intake enable row level security;
revoke all on xray_intake from anon, authenticated;
create index if not exists xray_intake_delete_after on xray_intake (delete_after);

create or replace function purge_xray_intake() returns integer
language sql security definer set search_path = public as $$
  with gone as (delete from xray_intake where delete_after < now() returning 1) select count(*)::int from gone;
$$;
revoke all on function purge_xray_intake() from public, anon, authenticated;

-- One row per (email, file): a retry after a lost reply is stored once and intake gets the first row's id back
-- (supabase-store.js on_conflict=email,sha256). Older duplicate pairs, if any, keep their first row.
delete from xray_intake a using xray_intake b
 where a.email = b.email and a.sha256 = b.sha256 and (a.created_at, a.id) > (b.created_at, b.id);
create unique index if not exists xray_intake_email_file on xray_intake (email, sha256);

-- Database-side schedule for the 14-day deletion (audit 17 Dec 2026). pg_cron is free on Supabase; the same job name
-- is updated, not duplicated, when this file runs again. Where pg_cron is missing the file still applies and warns.
do $$ begin
  if to_regnamespace('cron') is null and exists (select 1 from pg_available_extensions where name = 'pg_cron') then
    begin
      create extension if not exists pg_cron with schema pg_catalog;
    exception when others then
      raise warning 'pg_cron could not be enabled (%): turn it on in Supabase > Database > Extensions, then run this file again', sqlerrm;
    end;
  end if;
  if to_regnamespace('cron') is not null then
    perform cron.schedule('ledger-purge-xray-intake', '17 * * * *', 'select public.purge_xray_intake()');
  else
    raise warning 'pg_cron is not installed: purge_xray_intake() has no database schedule on this server';
  end if;
end $$;

-- JobCard: a technician's number is the phone he signed in with (independent audit, 17 Dec 2026, Fix 1).
-- Run AFTER schema.sql and 0001. Safe to apply twice. Tests: bash 02-jobcard/supabase/test.sh
-- Before: technicians.phone was any number the signed-in user typed, with no unique rule. The WhatsApp bot finds the
-- account by that number, so a second account that saved a victim's number received the victim's job cards, customers
-- and bills. Now: (1) one account per phone number, (2) for the app (role authenticated) the phone is always copied from
-- the verified login (the JWT "phone" claim, e.g. 919000022222 -> 9000022222), whatever the app sends.
-- The server (service_role, the bot) is not changed by the trigger.
create unique index if not exists technicians_phone_key on public.technicians (phone);

create or replace function public.verified_phone() returns trigger language plpgsql set search_path = public, pg_temp as $$
declare v text;
begin
  if current_user in ('authenticated', 'anon') then
    v := right(regexp_replace(coalesce(auth.jwt() ->> 'phone', ''), '\D', '', 'g'), 10);
    if v !~ '^[6-9][0-9]{9}$' then
      raise exception 'sign in with your Indian mobile number first' using errcode = 'insufficient_privilege';
    end if;
    new.phone := v;
  end if;
  return new;
end $$;
revoke all on function public.verified_phone() from public, anon, authenticated;
-- named so it runs after technicians_plan_guard (Postgres fires row triggers in name order)
drop trigger if exists technicians_verified_phone on public.technicians;
create trigger technicians_verified_phone before insert or update on public.technicians for each row execute function public.verified_phone();

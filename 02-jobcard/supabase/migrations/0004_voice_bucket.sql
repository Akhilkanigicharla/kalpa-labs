-- JobCard: private storage for voice notes + dated WhatsApp consent (independent audit, 17 Dec 2026, checks 123 and 74).
-- Run AFTER schema.sql and the earlier migrations. Safe to apply twice. Tests: bash 02-jobcard/supabase/test.sh
-- 1. The Expo app uploads notes to voice/<technician id>/<job id>.wav. The bucket is private and a technician can only
--    read or write files under his own id.
-- 2. customers.opted_in_at: when the WhatsApp opt-in tick was set (cleared when it is unticked), stamped by the database.
do $$ begin
  if to_regclass('storage.buckets') is not null then
    insert into storage.buckets (id, name, public) values ('voice', 'voice', false) on conflict (id) do update set public = false;
    execute 'drop policy if exists voice_own_read on storage.objects';
    execute 'drop policy if exists voice_own_write on storage.objects';
    execute 'drop policy if exists voice_own_update on storage.objects';
    execute $p$create policy voice_own_read on storage.objects for select to authenticated
      using (bucket_id = 'voice' and (storage.foldername(name))[1] = auth.uid()::text)$p$;
    execute $p$create policy voice_own_write on storage.objects for insert to authenticated
      with check (bucket_id = 'voice' and (storage.foldername(name))[1] = auth.uid()::text)$p$;
    execute $p$create policy voice_own_update on storage.objects for update to authenticated
      using (bucket_id = 'voice' and (storage.foldername(name))[1] = auth.uid()::text)
      with check (bucket_id = 'voice' and (storage.foldername(name))[1] = auth.uid()::text)$p$;
  end if;
end $$;

alter table public.customers add column if not exists opted_in_at timestamptz;
create or replace function public.stamp_opt_in() returns trigger language plpgsql set search_path = public, pg_temp as $$
begin
  if new.opted_in_whatsapp and (tg_op = 'INSERT' or not old.opted_in_whatsapp) then new.opted_in_at := now();
  elsif not new.opted_in_whatsapp then new.opted_in_at := null;
  elsif tg_op = 'UPDATE' then new.opted_in_at := old.opted_in_at;   -- the app can't back-date consent
  end if;
  return new;
end $$;
revoke all on function public.stamp_opt_in() from public, anon, authenticated;
drop trigger if exists customers_opt_in_at on public.customers;
create trigger customers_opt_in_at before insert or update on public.customers for each row execute function public.stamp_opt_in();

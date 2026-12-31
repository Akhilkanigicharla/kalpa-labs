-- After a restore: all 7 tables are there and every one keeps row-level security on.
do $$ declare n int; begin
  select count(*) into n from pg_class where relnamespace = 'public'::regnamespace and relkind = 'r' and relrowsecurity
    and relname in ('customers','leads','products','orders','jobs','agent_results','events');
  if n <> 7 then raise exception 'kalpa-brain: expected 7 tables with row-level security, found %', n; end if;
end $$;

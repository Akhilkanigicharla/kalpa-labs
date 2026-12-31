-- Kalpa brain database, Supabase project kalpa-brain (created 31 Dec 2026 on Akhil's "Yes, create it").
-- Applied there as migration brain_core_tables. Private: row-level security on every table and no policies, so only the
-- server-side key reads or writes; the public roles have no grants. Customer details never come into this repository.
create table public.customers (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  name text, email text, phone text, country text,
  source text,
  marketing_consent boolean not null default false,
  notes text
);
create unique index customers_email_key on public.customers (lower(email)) where email is not null;
create table public.leads (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  customer_id bigint references public.customers(id) on delete set null,
  channel text not null,
  status text not null default 'new' check (status in ('new','contacted','replied','won','lost')),
  product text, next_step text, owner_agent text
);
create table public.products (  -- a read-only copy of the checkout list; prices are set there, never here
  key text primary key,
  name text not null,
  amount_minor integer not null check (amount_minor >= 0),
  currency text not null,
  on_sale boolean not null,
  synced_from text not null,
  synced_at timestamptz not null default now()
);
create table public.orders (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  customer_id bigint references public.customers(id) on delete set null,
  product_key text references public.products(key),
  amount_minor integer not null check (amount_minor >= 0),
  currency text not null,
  provider text not null check (provider in ('razorpay','paypal','other')),
  provider_ref text not null,
  status text not null check (status in ('paid','refunded','failed','pending')),
  unique (provider, provider_ref)
);
create table public.jobs (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  agent text not null, team text, title text not null,
  status text not null default 'open' check (status in ('open','working','done','held','rejected')),
  record_entry_id text
);
create table public.agent_results (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  job_id bigint references public.jobs(id) on delete cascade,
  model text, tokens_in integer, tokens_out integer,
  verdict text, checked_by text
);
create table public.events (
  id bigint generated always as identity primary key,
  at timestamptz not null default now(),
  actor text not null, kind text not null, ref text, detail jsonb
);
do $$ declare t text; begin
  foreach t in array array['customers','leads','products','orders','jobs','agent_results','events'] loop
    execute format('alter table public.%I enable row level security', t);
    execute format('alter table public.%I force row level security', t);
    if exists (select 1 from pg_roles where rolname = 'anon') then
      execute format('revoke all on public.%I from anon, authenticated', t);
    end if;
  end loop;
end $$;
create index leads_status_idx on public.leads (status);
create index orders_created_idx on public.orders (created_at);
create index agent_results_job_idx on public.agent_results (job_id);

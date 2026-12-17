-- JobCard: the bot saves a confirmed job in ONE transaction (independent audit, 17 Dec 2026, Fix 6 / check 20).
-- Run AFTER schema.sql and the earlier migrations. Safe to apply twice. Tests: bash 02-jobcard/supabase/test.sh
-- Before: four separate REST writes (customer, job card, invoice number, invoice). If the invoice failed after the number
-- was taken, the GST series had a gap (CGST Rule 46 wants consecutive numbers) and the next ✅ made a second job card.
-- Now the customer upsert, the job card, the next number and the invoice are one function call: all or nothing.
create or replace function public.save_job_and_invoice(p_tech uuid, p_customer jsonb, p_job jsonb, p_bill jsonb,
  p_date date default (now() at time zone 'Asia/Kolkata')::date)
returns jsonb language plpgsql security definer set search_path = public, pg_temp as $$
declare v_cust uuid; v_job uuid; v_inv uuid; v_no text;
        v_phone text := nullif(p_customer ->> 'phone', ''); v_name text := nullif(p_customer ->> 'name', '');
begin
  if p_tech is null then raise exception 'no technician'; end if;
  if v_phone is not null then          -- a repeat customer (same phone) keeps one row; blanks never wipe a saved name/area
    insert into public.customers (technician_id, name, phone, area)
    values (p_tech, coalesce(v_name, 'Customer'), v_phone, nullif(p_customer ->> 'area', ''))
    on conflict (technician_id, phone) do update
      set name = coalesce(v_name, customers.name), area = coalesce(excluded.area, customers.area)
    returning id into v_cust;
  elsif v_name is not null then
    insert into public.customers (technician_id, name, area) values (p_tech, v_name, nullif(p_customer ->> 'area', ''))
    returning id into v_cust;
  end if;
  insert into public.job_cards (technician_id, customer_id, status, appliance, brand, capacity_tons, issues, parts, transcript, next_service, visited_at)
  values (p_tech, v_cust, 'invoiced', nullif(p_job ->> 'appliance', ''), nullif(p_job ->> 'brand', ''), (p_job ->> 'capacity_tons')::numeric,
          coalesce(array(select jsonb_array_elements_text(coalesce(p_job -> 'issues', '[]'::jsonb))), '{}'),
          coalesce(p_job -> 'parts', '[]'::jsonb), nullif(p_job ->> 'transcript', ''), (p_job ->> 'next_service')::date, now())
  returning id into v_job;
  v_no := public.next_invoice_no_for(p_tech, p_date);
  insert into public.invoices (technician_id, job_card_id, customer_id, number, fy, kind, issued_on, lines,
                               taxable_paise, cgst_paise, sgst_paise, igst_paise, payable_paise, place_of_supply)
  values (p_tech, v_job, v_cust, v_no, split_part(v_no, '/', 2), p_bill ->> 'kind', p_date, p_bill -> 'lines',
          (p_bill ->> 'taxable_paise')::bigint, coalesce((p_bill ->> 'cgst_paise')::bigint, 0), coalesce((p_bill ->> 'sgst_paise')::bigint, 0),
          coalesce((p_bill ->> 'igst_paise')::bigint, 0), (p_bill ->> 'payable_paise')::bigint, coalesce(p_bill ->> 'place_of_supply', 'Telangana'))
  returning id into v_inv;
  return jsonb_build_object('number', v_no, 'customer_id', v_cust, 'job_card_id', v_job, 'invoice_id', v_inv);
end $$;
revoke all on function public.save_job_and_invoice(uuid, jsonb, jsonb, jsonb, date) from public, anon, authenticated;
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant execute on function public.save_job_and_invoice(uuid, jsonb, jsonb, jsonb, date) to service_role;
  end if;
end $$;

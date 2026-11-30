-- FairQuote: public, aggregate-only price stats for SEO pages.
-- Returns one row per (trade, service, city) with at least 5 REAL reports.
-- Sample/seed rows are excluded. Individual reports are never exposed.
create or replace function public.public_price_stats(min_n int default 5)
returns table (
  trade text, service text, city text,
  n bigint, p25 numeric, median numeric, p75 numeric,
  latest_month text
)
language sql
stable
security definer
set search_path = ''
as $$
  select r.trade, r.service, r.city,
         count(*)                                                        as n,
         round(percentile_cont(0.25) within group (order by r.price)::numeric) as p25,
         round(percentile_cont(0.50) within group (order by r.price)::numeric) as median,
         round(percentile_cont(0.75) within group (order by r.price)::numeric) as p75,
         max(r.job_month)::text                                          as latest_month
  from public.reports r
  where coalesce(r.is_sample, false) = false
    and r.price is not null
    and r.city is not null
  group by r.trade, r.service, r.city
  having count(*) >= greatest(min_n, 5)   -- never go below 5, even if asked
$$;

revoke all on function public.public_price_stats(int) from public;
grant execute on function public.public_price_stats(int) to anon, authenticated;

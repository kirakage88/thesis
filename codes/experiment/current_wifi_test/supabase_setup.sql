-- Run once in the Supabase dashboard: SQL Editor.
create table if not exists current_readings (
  id             bigint generated always as identity primary key,
  created_at     timestamptz not null default now(),
  node_id        smallint not null,
  boot_id        bigint   not null,  -- random per power-up
  seq            bigint   not null,  -- counts up by 1 each second
  t_first_utc_ms bigint   not null,  -- time of the first sample (NTP)
  samples        jsonb    not null,  -- 10 readings at 10 Hz
  rssi           smallint
);
alter table current_readings enable row level security;
-- the node may only add rows; it cannot read, change or delete them
create policy "node inserts" on current_readings for insert to anon with check (true);

-- After a test: rows received and missing per power-up (repeats counted once).
select boot_id,
       count(distinct seq)                         as received,
       max(seq) - min(seq) + 1 - count(distinct seq) as missing,
       count(*) - count(distinct seq)              as repeats,
       to_timestamp(min(t_first_utc_ms) / 1000.0)  as first_utc,
       to_timestamp(max(t_first_utc_ms) / 1000.0)  as last_utc,
       round(avg(rssi))                            as rssi_mean
from current_readings
group by boot_id
order by first_utc desc;

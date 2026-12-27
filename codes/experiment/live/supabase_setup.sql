-- The database of the real live dashboard. Plan: documents/plans/2026-12-25_real_live_dashboard.md
-- Run in the dashboard's Supabase project (not the current node's): SQL Editor, paste everything, Run.
-- Running it again is safe: it adds what is new and deletes nothing.
-- Rows with simulated = true come from simulate_live.py. They were not measured, and the page says so.

create table if not exists buildings (
  id    smallint primary key,
  name  text not null unique
);

create table if not exists units (
  id           text primary key,                          -- S104-1
  building_id  smallint not null references buildings,
  room         text not null,
  floor        smallint not null,
  brand        text
);

-- One second of one unit. A sensor that sent nothing is null.
create table if not exists readings (
  unit_id       text not null references units,
  measured_at   timestamptz not null,
  room_temp     real,   -- °C
  humidity      real,   -- %
  inlet_temp    real,   -- °C
  outlet_temp   real,   -- °C
  coil_temp     real,   -- °C
  current_amps  real,   -- A
  vibration     real,   -- m/s², RMS
  air_speed     real,   -- m/s
  primary key (unit_id, measured_at)
);
create index if not exists readings_by_time on readings (measured_at);

-- What each feature means, and its values in healthy units (empty until the real healthy data exist).
create table if not exists features (
  id            smallint primary key,
  name          text not null unique,                      -- the column in windows
  sensor_group  text not null check (sensor_group in ('ambient', 'thermal', 'current', 'vibration', 'airflow')),
  measured_in   text not null,
  healthy_mean  real,
  healthy_sd    real,
  usual_low     real,
  usual_high    real
);

-- Ten seconds of one unit: the 20 features.
create table if not exists windows (
  id                 uuid primary key,
  unit_id            text not null references units,
  started_at         timestamptz not null,
  ambient_temp_mean  real,
  ambient_temp_std   real,
  ambient_rh_mean    real,
  ambient_rh_std     real,
  inlet_temp_mean    real,
  inlet_temp_std     real,
  outlet_temp_mean   real,
  outlet_temp_std    real,
  coil_temp_mean     real,
  coil_temp_std      real,
  delta_t_mean       real,
  delta_t_std        real,
  current_mean       real,
  current_std        real,
  current_slope      real,
  vib_rms            real,
  vib_kurtosis       real,
  vib_peak_freq      real,
  airflow_mean       real,
  airflow_std        real,
  unique (unit_id, started_at)
);
create index if not exists windows_by_time on windows (started_at);

create table if not exists models (
  id              smallint primary key,
  name            text not null unique,
  lowest_healthy  real not null,                           -- shown as 0 on the dashboard
  alert_limit     real not null,                           -- shown as 1 on the dashboard
  trained_at      timestamptz not null
);

create table if not exists scores (
  window_id     uuid not null references windows on delete cascade,
  model_id      smallint not null references models,
  window_score  real not null,                             -- these 10 seconds
  minute_score  real,                                      -- median of the last six windows
  primary key (window_id, model_id)
);

-- One period above a model's limit. ended_at is empty while it goes on.
create table if not exists alerts (
  id             uuid primary key,
  unit_id        text not null references units,
  model_id       smallint not null references models,
  sensor_group   text not null check (sensor_group in ('ambient', 'thermal', 'current', 'vibration', 'airflow')),
  started_at     timestamptz not null,
  ended_at       timestamptz,
  highest_score  real not null
);
create index if not exists alerts_by_time on alerts (started_at);

-- The latest vibration spectrum of each unit (added 2026-12-27). amp[1..500] is m/s² at 0.1 to 50 Hz.
create table if not exists spectra (
  unit_id      text primary key references units,
  measured_at  timestamptz not null,
  amp          real[] not null,
  simulated    boolean not null default false
);

-- Marks what was not measured (added 2026-12-25).
alter table readings add column if not exists simulated boolean not null default false;
alter table windows  add column if not exists simulated boolean not null default false;
alter table alerts   add column if not exists simulated boolean not null default false;
alter table models   add column if not exists simulated boolean not null default false;  -- trained on synthetic data
create index if not exists readings_simulated on readings (unit_id) where simulated;

-- When each unit last sent something, and whether any of it is simulated.
create or replace view last_seen with (security_invoker = true) as
  select unit_id, max(measured_at) as measured_at, bool_or(simulated) as simulated from readings group by unit_id;

-- Scores with their unit and time, for the page.
create or replace view window_scores with (security_invoker = true) as
  select w.unit_id, w.started_at, s.model_id, s.window_score, s.minute_score
  from scores s join windows w on w.id = s.window_id;

-- The highest score of every minute, for the history.
create or replace view minute_scores with (security_invoker = true) as
  select unit_id, model_id, date_trunc('minute', started_at) as minute, max(minute_score) as score
  from window_scores where minute_score is not null group by 1, 2, 3;

-- Access: the public key may only read. Only the laptop, with the secret key, may write.
do $$
declare t text;
begin
  foreach t in array array['buildings', 'units', 'readings', 'features', 'windows', 'models', 'scores', 'alerts', 'spectra'] loop
    execute format('alter table %I enable row level security', t);
    execute format('drop policy if exists "everyone reads" on %I', t);
    execute format('create policy "everyone reads" on %I for select to anon using (true)', t);
    execute format('revoke all on %I from anon, authenticated', t);
    execute format('grant select on %I to anon', t);
    execute format('grant select, insert, update on %I to service_role', t);
  end loop;
end $$;
revoke all on last_seen, window_scores, minute_scores from anon, authenticated;
grant select on last_seen, window_scores, minute_scores to anon, service_role;

-- The reset button in Setup. The page is public, so it needs a code that only the researchers know.
-- Choose one yourself, in the SQL Editor (8 characters or more, not a password you use elsewhere):
--   select set_reset_code('your own code');
create table if not exists reset_code (
  only_row    boolean primary key default true check (only_row),
  salt        text not null,
  hash        text not null,                               -- the code itself is not saved
  wrong       smallint not null default 0,
  last_wrong  timestamptz
);
alter table reset_code enable row level security;
revoke all on reset_code from anon, authenticated, service_role;

create or replace function set_reset_code(code text) returns text
language plpgsql security definer set search_path = '' as $$
declare s text := pg_catalog.gen_random_uuid()::text;
begin
  if code is null or length(code) < 8 then raise exception 'Use at least 8 characters.'; end if;
  insert into public.reset_code (salt, hash) values (s, encode(sha256(convert_to(s || code, 'UTF8')), 'hex'))
  on conflict (only_row) do update set salt = excluded.salt, hash = excluded.hash, wrong = 0, last_wrong = null;
  return 'saved';
end $$;

-- Answers ok, wrong, wait (ten wrong codes: 15 minutes) or not set. Units, features and real models always stay.
create or replace function reset_data(code text, everything boolean default false) returns text
language plpgsql security definer set search_path = '' as $$
declare saved public.reset_code;
begin
  select * into saved from public.reset_code where only_row for update;
  if not found then return 'not set'; end if;
  if saved.wrong >= 10 and saved.last_wrong > now() - interval '15 minutes' then return 'wait'; end if;
  if code is null or saved.hash <> encode(sha256(convert_to(saved.salt || code, 'UTF8')), 'hex') then
    update public.reset_code set last_wrong = now(),
      wrong = case when last_wrong > now() - interval '15 minutes' then wrong + 1 else 1 end where only_row;
    return 'wrong';
  end if;
  update public.reset_code set wrong = 0, last_wrong = null where only_row;
  delete from public.alerts   where everything or simulated;
  delete from public.windows  where everything or simulated;  -- and their scores
  delete from public.readings where everything or simulated;
  delete from public.spectra  where everything or simulated;
  if exists (select 1 from public.models where simulated) then
    delete from public.models m where m.simulated and not exists (select 1 from public.scores s where s.model_id = m.id);
    update public.features set healthy_mean = null, healthy_sd = null, usual_low = null, usual_high = null where id > 0;
  end if;
  return 'ok';
end $$;
revoke all on function set_reset_code(text), reset_data(text, boolean) from public, anon, authenticated, service_role;
grant execute on function reset_data(text, boolean) to anon;

insert into buildings (id, name) values (1, 'SBM'), (2, 'Engineering') on conflict do nothing;

-- The units in the floor plan drawings. Add the others here, or with one more line like these.
insert into units (id, building_id, room, floor, brand) values
  ('S104-1', 1, '104', 1, 'Carrier'),
  ('S105-1', 1, '105', 1, 'Carrier'),
  ('S106-1', 1, '106', 1, 'Carrier'),
  ('S107-1', 1, '107', 1, 'Carrier'),
  ('S205-1', 1, '205', 2, 'Carrier'),
  ('E101-1', 2, '101', 1, 'Carrier'),
  ('E102-1', 2, '102', 1, 'Carrier'),
  ('E103-1', 2, '103', 1, 'Carrier'),
  ('E103-2', 2, '103', 1, 'Mitsubishi'),
  ('E204-1', 2, '204', 2, 'Carrier'),
  ('E204-2', 2, '204', 2, 'Carrier'),
  ('E204-3', 2, '204', 2, 'Carrier'),
  ('E204-4', 2, '204', 2, 'Midea'),
  ('E204-5', 2, '204', 2, 'Carrier'),
  ('E204-6', 2, '204', 2, 'Carrier'),
  ('E204-7', 2, '204', 2, 'Carrier')
on conflict do nothing;

insert into features (id, name, sensor_group, measured_in) values
  (1, 'ambient_temp_mean', 'ambient', '°C'),
  (2, 'ambient_temp_std', 'ambient', '°C'),
  (3, 'ambient_rh_mean', 'ambient', '%'),
  (4, 'ambient_rh_std', 'ambient', '%'),
  (5, 'inlet_temp_mean', 'thermal', '°C'),
  (6, 'inlet_temp_std', 'thermal', '°C'),
  (7, 'outlet_temp_mean', 'thermal', '°C'),
  (8, 'outlet_temp_std', 'thermal', '°C'),
  (9, 'coil_temp_mean', 'thermal', '°C'),
  (10, 'coil_temp_std', 'thermal', '°C'),
  (11, 'delta_t_mean', 'thermal', '°C'),
  (12, 'delta_t_std', 'thermal', '°C'),
  (13, 'current_mean', 'current', 'A'),
  (14, 'current_std', 'current', 'A'),
  (15, 'current_slope', 'current', 'A/s'),
  (16, 'vib_rms', 'vibration', 'm/s²'),
  (17, 'vib_kurtosis', 'vibration', ''),
  (18, 'vib_peak_freq', 'vibration', 'Hz'),
  (19, 'airflow_mean', 'airflow', 'm/s'),
  (20, 'airflow_std', 'airflow', 'm/s')
on conflict do nothing;

notify pgrst, 'reload schema';

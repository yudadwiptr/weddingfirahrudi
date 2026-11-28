-- =====================================================================
-- Undangan Firah & Rudi — tabel RSVP & ucapan
-- Jalankan sekali di Supabase: SQL Editor → New query → paste → Run
-- =====================================================================

create table if not exists public.wishes (
  id          bigint generated always as identity primary key,
  name        text        not null check (char_length(trim(name)) between 1 and 50),
  status      text        not null check (status in ('Hadir', 'Tidak Hadir')),
  guest_count smallint    not null default 1 check (guest_count between 1 and 4),
  message     text        not null check (char_length(trim(message)) between 1 and 400),
  created_at  timestamptz not null default now()
);

create index if not exists wishes_created_at_idx on public.wishes (created_at desc);

-- Row Level Security: tamu (anon) hanya boleh MEMBACA dan MENAMBAH.
-- Tidak ada izin ubah/hapus dari browser; hapus ucapan lewat dashboard Supabase.
alter table public.wishes enable row level security;

drop policy if exists "Tamu dapat membaca ucapan" on public.wishes;
create policy "Tamu dapat membaca ucapan"
  on public.wishes for select
  to anon, authenticated
  using (true);

drop policy if exists "Tamu dapat mengirim ucapan" on public.wishes;
create policy "Tamu dapat mengirim ucapan"
  on public.wishes for insert
  to anon, authenticated
  with check (true);

-- Realtime: ucapan baru langsung muncul di layar tamu lain
do $$
begin
  if not exists (
    select 1 from pg_publication_tables
    where pubname = 'supabase_realtime' and schemaname = 'public' and tablename = 'wishes'
  ) then
    alter publication supabase_realtime add table public.wishes;
  end if;
end $$;

-- Rekap kehadiran (opsional, untuk dilihat mempelai di Table Editor / SQL Editor):
-- select status, count(*) as jumlah_rsvp, sum(guest_count) as total_tamu
-- from public.wishes group by status;

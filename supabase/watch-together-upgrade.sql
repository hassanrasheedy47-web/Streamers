-- BADBOY TV Watch Together upgrade
-- Run this entire script in Supabase Dashboard -> SQL Editor.

alter table public.watch_parties
  add column if not exists media_title text,
  add column if not exists media_type text,
  add column if not exists media_id bigint,
  add column if not exists updated_at timestamptz not null default now();

create unique index if not exists watch_parties_room_code_uidx
  on public.watch_parties (room_code);

create table if not exists public.watch_party_members (
  room_id uuid not null references public.watch_parties(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  joined_at timestamptz not null default now(),
  primary key (room_id, user_id)
);

create table if not exists public.watch_party_messages (
  id uuid primary key default gen_random_uuid(),
  room_id uuid not null references public.watch_parties(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  username text not null default 'Viewer',
  message text not null check (char_length(message) between 1 and 500),
  created_at timestamptz not null default now()
);

create index if not exists watch_party_messages_room_created_idx
  on public.watch_party_messages (room_id, created_at);

alter table public.watch_parties enable row level security;
alter table public.watch_party_members enable row level security;
alter table public.watch_party_messages enable row level security;

drop policy if exists "Watch parties readable by signed in users" on public.watch_parties;
create policy "Watch parties readable by signed in users"
  on public.watch_parties for select to authenticated using (true);

drop policy if exists "Users create own watch parties" on public.watch_parties;
create policy "Users create own watch parties"
  on public.watch_parties for insert to authenticated
  with check (auth.uid() = host_user_id);

drop policy if exists "Hosts update own watch parties" on public.watch_parties;
create policy "Hosts update own watch parties"
  on public.watch_parties for update to authenticated
  using (auth.uid() = host_user_id)
  with check (auth.uid() = host_user_id);

drop policy if exists "Hosts delete own watch parties" on public.watch_parties;
create policy "Hosts delete own watch parties"
  on public.watch_parties for delete to authenticated
  using (auth.uid() = host_user_id);

drop policy if exists "Members read own membership" on public.watch_party_members;
create policy "Members read own membership"
  on public.watch_party_members for select to authenticated
  using (auth.uid() = user_id);

drop policy if exists "Users join rooms as themselves" on public.watch_party_members;
create policy "Users join rooms as themselves"
  on public.watch_party_members for insert to authenticated
  with check (auth.uid() = user_id);

drop policy if exists "Users leave own rooms" on public.watch_party_members;
create policy "Users leave own rooms"
  on public.watch_party_members for delete to authenticated
  using (auth.uid() = user_id);

drop policy if exists "Room members read chat" on public.watch_party_messages;
create policy "Room members read chat"
  on public.watch_party_messages for select to authenticated
  using (exists (
    select 1 from public.watch_party_members m
    where m.room_id = watch_party_messages.room_id
      and m.user_id = auth.uid()
  ));

drop policy if exists "Room members send chat" on public.watch_party_messages;
create policy "Room members send chat"
  on public.watch_party_messages for insert to authenticated
  with check (
    auth.uid() = user_id
    and exists (
      select 1 from public.watch_party_members m
      where m.room_id = watch_party_messages.room_id
        and m.user_id = auth.uid()
    )
  );

-- Enable Supabase Realtime for room updates and new chat messages.
do $$
begin
  alter publication supabase_realtime add table public.watch_parties;
exception when duplicate_object then null;
end $$;

do $$
begin
  alter publication supabase_realtime add table public.watch_party_messages;
exception when duplicate_object then null;
end $$;

-- BADBOY TV Watch Together playback sync upgrade
-- Adds shared playback state for native HTML5 video links.
alter table public.watch_parties
  add column if not exists sync_state jsonb;

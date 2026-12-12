-- TrustPose stores no video. The cleanup migration tried to drop the old upload
-- policies and buckets in one block; Supabase refuses direct bucket deletes, which
-- rolled back the policy drops too. Drop the policies on their own here.
-- Empty buckets are removed through the Storage API (see backend/supabase/README.md).
drop policy if exists "read own uploads" on storage.objects;
drop policy if exists "insert own uploads" on storage.objects;
drop policy if exists "update own uploads" on storage.objects;
drop policy if exists "delete own uploads" on storage.objects;

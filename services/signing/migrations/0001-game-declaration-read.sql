-- Apply as the DBA role after reviewing the existing policy. This script adds
-- only read access to the public game metadata needed for approval binding.
-- It does not provision roles, change table grants or permit business writes.
BEGIN;
ALTER POLICY nsa_signer_read ON public.records TO nsa_signer
  USING (kind IN ('schema','game','release','rights','manifest','evidence','app_update','app_update_candidate','revoked_key','policy_sequence','policy_snapshot'));
COMMIT;

-- DBA-reviewed deployment example. Run only after provisioning these separate
-- non-owner, non-superuser roles and the explicit schema migration.
-- Do not give any service BYPASSRLS, schema ownership or shared credentials.
GRANT USAGE ON SCHEMA public TO nsa_api, nsa_worker, nsa_signer;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO nsa_api, nsa_worker;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM nsa_signer;
GRANT SELECT, INSERT, UPDATE ON records TO nsa_signer;
GRANT INSERT ON audit TO nsa_signer;
ALTER TABLE records ENABLE ROW LEVEL SECURITY;
CREATE POLICY nsa_business_read ON records FOR SELECT TO nsa_api, nsa_worker USING (true);
CREATE POLICY nsa_business_insert ON records FOR INSERT TO nsa_api, nsa_worker
  WITH CHECK (kind NOT IN ('policy_sequence','policy_snapshot','schema'));
CREATE POLICY nsa_business_update ON records FOR UPDATE TO nsa_api, nsa_worker
  USING (kind NOT IN ('policy_snapshot','schema')) WITH CHECK (kind NOT IN ('policy_snapshot','schema'));
CREATE POLICY nsa_business_delete ON records FOR DELETE TO nsa_api, nsa_worker
  USING (kind NOT IN ('policy_sequence','policy_snapshot','schema'));
-- Business publication handlers may lock the sequence with an exact no-op;
-- only the signer can advance the sequence or replace cached signed policy.
CREATE FUNCTION nsa_protect_policy_sequence() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF current_user IN ('nsa_api','nsa_worker') AND OLD.kind='policy_sequence'
     AND to_jsonb(NEW) IS DISTINCT FROM to_jsonb(OLD) THEN
    RAISE EXCEPTION 'The policy sequence is signer-owned';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER nsa_policy_sequence_guard BEFORE UPDATE ON records
  FOR EACH ROW EXECUTE FUNCTION nsa_protect_policy_sequence();
CREATE POLICY nsa_signer_read ON records FOR SELECT TO nsa_signer
  USING (kind IN ('schema','game','release','rights','manifest','evidence','app_update','app_update_candidate','revoked_key','policy_sequence','policy_snapshot'));
CREATE POLICY nsa_signer_policy_insert ON records FOR INSERT TO nsa_signer
  WITH CHECK (kind = 'policy_snapshot' AND identity IN ('official','internal'));
CREATE POLICY nsa_signer_policy_update ON records FOR UPDATE TO nsa_signer
  USING ((kind='policy_sequence' AND identity='global') OR (kind='policy_snapshot' AND identity IN ('official','internal')))
  WITH CHECK ((kind='policy_sequence' AND identity='global') OR (kind='policy_snapshot' AND identity IN ('official','internal')));

"""Real HTTP/transaction regressions using an in-memory S3 transport.

Synthetic content only; these are not production-provider or game acceptance.
"""
from copy import deepcopy
from io import BytesIO
import hashlib
from concurrent.futures import ThreadPoolExecutor
from threading import Event, Lock

import pytest
from sqlalchemy import select, func
from catalog.db import Record, change
from catalog.contracts import validate
from test_distribution import call, release, bootstrap
from test_consistent_recovery_round import evidence_fixture


class MissingUpload(Exception):
    response = {'Error': {'Code': 'NoSuchUpload'}}


class MemoryS3:
    def __init__(self):
        self.objects, self.grants, self.multipart = {}, [], {}
        self.copies = 0
        self.corrupt = False
        self.before_copy = lambda: None
    def generate_presigned_url(self, operation, Params, ExpiresIn):
        self.grants.append((operation, deepcopy(Params), ExpiresIn))
        return 'https://objects.invalid/grant/' + str(len(self.grants))
    def create_multipart_upload(self, Bucket, Key):
        assert Key.startswith('uploads/')
        self.multipart[Key] = 'upload-test'
        return {'UploadId': 'upload-test'}
    def complete_multipart_upload(self, Bucket, Key, UploadId, MultipartUpload):
        if Key not in self.multipart: raise MissingUpload()
        assert self.multipart.pop(Key) == UploadId
        assert MultipartUpload['Parts'] == [{'PartNumber': 1, 'ETag': '"etag-1"'}]
        # The fixture has already supplied the uploaded bytes to this key.
        assert Key in self.objects
    def head_object(self, Bucket, Key):
        return {'ContentLength': len(self.objects[Key]), 'ETag': '"' + hashlib.sha256(self.objects[Key]).hexdigest() + '"'}
    def get_object(self, Bucket, Key):
        return {**self.head_object(Bucket, Key), 'Body': BytesIO(self.objects[Key])}
    def copy(self, source, bucket, key, Config):
        assert source['Key'] == 'uploads/' + key and not key.startswith('uploads/')
        assert Config.multipart_threshold == 64 * 1024 * 1024
        self.before_copy()
        self.copies += 1
        self.objects[key] = b'corrupt-copy' if self.corrupt else bytes(self.objects[source['Key']])
    def abort_multipart_upload(self, Bucket, Key, UploadId):
        self.multipart.pop(Key, None)


def staged(system, data):
    platform, client, tokens = system
    s3 = platform.objects.s3 = MemoryS3()
    response = call(client, tokens['editor'], '/admin/v1/artifact-uploads', {
        'kind': 'rights_document', 'bytes': str(len(data)), 'sha256': hashlib.sha256(data).hexdigest(),
        'content_type': 'application/octet-stream'})
    assert response.is_success, response.text
    grant = response.json()
    s3.objects['uploads/' + grant['object_id']] = data
    return platform, client, tokens, s3, grant


def complete(client, token, grant, **extra):
    return call(client, token, '/admin/v1/artifact-uploads/' + grant['object_id'] + '/complete', {
        'expected_revision': 1, 'reason': 'Synthetic staged upload full readback regression.', **extra})


def test_verified_s3_object_is_immutable_under_replayed_single_put_and_stale_completion(system):
    data = b'original permitted synthetic material'
    platform, client, tokens, s3, grant = staged(system, data)
    operation, params, ttl = s3.grants[-1]
    assert operation == 'put_object' and params['Key'] == 'uploads/' + grant['object_id'] and ttl == 900
    response = complete(client, tokens['editor'], grant)
    assert response.is_success, response.text
    assert response.json()['state'] == 'verified'
    access = call(client, tokens['editor'], '/admin/v1/artifacts/' + grant['object_id'] + '/access')
    assert access.is_success, access.text
    assert set(access.json()) == {'object_id', 'bytes', 'sha256', 'download_url', 'expires_at'}
    s3.objects[params['Key']] = b'changed through old PUT grant'
    assert s3.objects[grant['object_id']] == data
    assert complete(client, tokens['editor'], grant).status_code == 409
    assert s3.copies == 1
    with platform.sessions() as db:
        row = db.get(Record, ('artifact', grant['object_id']))
        assert row.state == 'verified' and row.data()['storage_seal'] == 1
    platform.signed_url(grant['object_id'], 'synthetic-reader')
    assert s3.grants[-1][0:2] == ('get_object', {'Bucket': platform.settings.s3_bucket, 'Key': grant['object_id']})


def test_corrupt_copy_cannot_verify_and_rolls_back_claim_for_correct_retry(system):
    platform, client, tokens, s3, grant = staged(system, b'exact bytes')
    s3.corrupt = True
    response = complete(client, tokens['editor'], grant)
    assert response.status_code == 422, response.text
    with platform.sessions() as db:
        row = db.get(Record, ('artifact', grant['object_id']))
        assert row.state == 'uploading' and row.revision == 1
    s3.corrupt = False
    assert complete(client, tokens['editor'], grant).is_success
    assert s3.objects[grant['object_id']] == b'exact bytes'


def test_competing_completer_claims_revision_before_any_final_copy(system, monkeypatch):
    import catalog.app as app_module
    _, client, tokens, s3, grant = staged(system, b'concurrently sealed fixture')
    copying, release_copy, second_claim = Event(), Event(), Event()
    actual_change, claim_lock, claims = app_module.change, Lock(), []
    def claim(db, row, expected, *args, **kwargs):
        if row.kind == 'artifact' and row.identity == grant['object_id'] and expected == 1:
            with claim_lock:
                claims.append(expected)
                if len(claims) == 2: second_claim.set()
        return actual_change(db, row, expected, *args, **kwargs)
    monkeypatch.setattr(app_module, 'change', claim)
    def block_copy():
        copying.set()
        assert release_copy.wait(10), 'test did not release controlled copy'
    s3.before_copy = block_copy
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(complete, client, tokens['editor'], grant)
        try:
            assert copying.wait(10)
            second = pool.submit(complete, client, tokens['editor'], grant)
            assert second_claim.wait(10)
        finally: release_copy.set()
        responses = [first.result(timeout=15), second.result(timeout=15)]
    assert sorted(r.status_code for r in responses) == [202, 409]
    assert s3.copies == 1 and s3.objects[grant['object_id']] == b'concurrently sealed fixture'


def test_multipart_part_grants_are_staged_and_lost_completion_can_retry_after_bad_copy(system):
    data = b'x' * (64 * 1024 * 1024)
    _, client, tokens, s3, grant = staged(system, data)
    assert grant['mode'] == 'multipart'
    response = call(client, tokens['editor'], '/admin/v1/artifact-uploads/' + grant['object_id'] + '/parts',
                    {'expected_revision': 1, 'part_numbers': [1]})
    assert response.is_success, response.text
    assert s3.grants[-1][0] == 'upload_part'
    assert s3.grants[-1][1]['Key'] == 'uploads/' + grant['object_id']
    parts = [{'part_number': 1, 'etag': '"etag-1"'}]
    s3.corrupt = True
    assert complete(client, tokens['editor'], grant, parts=parts).status_code == 422
    assert not s3.multipart
    s3.corrupt = False
    assert complete(client, tokens['editor'], grant, parts=parts).is_success
    s3.objects['uploads/' + grant['object_id']] = b'replay'
    assert s3.objects[grant['object_id']] == data


def test_legacy_unsealed_pending_s3_upload_is_rejected_and_can_be_aborted(system):
    platform, client, tokens, s3, grant = staged(system, b'legacy')
    with platform.sessions.begin() as db:
        row = db.get(Record, ('artifact', grant['object_id']))
        data = row.data(); data.pop('upload_storage_key')
        row.payload = __import__('json').dumps(data)  # Preserve revision 1 as a legacy on-disk fixture.
    assert complete(client, tokens['editor'], grant).status_code == 409
    assert s3.copies == 0
    response = call(client, tokens['editor'], '/admin/v1/artifact-uploads/' + grant['object_id'] + '/abort',
                    {'expected_revision': 1, 'reason': 'Abort pre-migration synthetic pending upload.'})
    assert response.is_success, response.text


def test_all_invisible_compatibility_request_is_not_empty_success_or_context(system, tmp_path):
    platform, client, _ = system
    release(system, tmp_path)
    token = bootstrap(platform, client, False)  # Official actor cannot see internal release.
    with platform.sessions() as db:
        before = db.scalar(select(func.count()).select_from(Record).where(Record.kind == 'capability'))
    response = call(client, token, '/v1/compatibility/evaluate', {'app_version_code': 1,
        'runtime_registry_sha256': 'd' * 64, 'release_ids': ['test-release'], 'capability': {'api_level': 31, 'abi': 'arm64-v8a'}})
    assert response.status_code == 404, response.text
    with platform.sessions() as db:
        assert db.scalar(select(func.count()).select_from(Record).where(Record.kind == 'capability')) == before


@pytest.mark.parametrize('tested,passed,allowed', [(['touch'], True, True), ([], True, True), (['controller'], True, False), (['touch'], False, False)])
def test_mode_evidence_is_explicit_declared_and_passing_without_promoting_legacy(system, tmp_path, tested, passed, allowed):
    platform, client, tokens = system
    token, request = evidence_fixture(system, tmp_path, 'experimental')
    old = call(client, token, '/v1/compatibility/evaluate', request).json()['evaluations'][0]['compatibility']['evidence_summary']
    assert 'input_modes_tested' not in old  # Old input_passed never means every mode was tested.
    with platform.sessions() as db:
        value = deepcopy(db.get(Record, ('evidence', 'fixture-experimental')).data())
    for field in ('runtime_fingerprint', 'recorded_release_revision'): value.pop(field, None)
    value.update(evidence_id='explicit-modes', input_passed=passed, input_modes_tested=tested, known_limitations=['Synthetic limitation'])
    response = call(client, tokens['editor'], '/admin/v1/compatibility-evidence', value)
    assert response.is_success == allowed, response.text
    if allowed:
        view = call(client, tokens['editor'], '/admin/v1/compatibility-evidence/explicit-modes')
        assert view.is_success, view.text
        assert view.json()['input_modes_tested'] == tested
        assert 'recorded_release_revision' not in view.json()
        validate(view.json(), 'domain.schema.json#/$defs/EvidenceView')
        current = call(client, token, '/v1/compatibility/evaluate', request)
        assert current.is_success, current.text
        summary = current.json()['evaluations'][0]['compatibility']['evidence_summary']
        assert summary['input_modes_tested'] == tested
        assert 'evidence_object_ids' not in summary

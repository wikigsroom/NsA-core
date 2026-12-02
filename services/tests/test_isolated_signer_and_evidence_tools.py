"""Exercise the isolated HTTP signer and host evidence tooling with positive controls."""
import base64
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit
from fastapi.testclient import TestClient
import pytest
from catalog.crypto import canonical, digest
from catalog.db import Record, create, change
from catalog.remote_signer import RemoteSigner
import catalog.remote_signer as remote
from signing.main import SignerSettings, create_signer_app
from test_distribution import release

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'devtools'))
from hall_notices import bundle, coordinates, CATALOG
from hall_perf import freeze, assemble, import_nvn
import hall_backup


def test_production_rpc_resolves_reviewed_facts_without_loading_an_api_private_key(system,tmp_path,monkeypatch):
    platform,_,_=system;manifest,_=release(system,tmp_path)
    token='controlled-signer-service-token-'*2
    settings=SignerSettings(platform.settings.signing_key,platform.settings.key_id,platform.settings.database_url,
        {hashlib.sha256(token.encode()).hexdigest():['public_key','release','app_update','policy:internal','policy:official']},mode='test')
    app=create_signer_app(settings)
    with TestClient(app,base_url='https://signer.test') as client:
        class Response:
            def __init__(self,value):self.value=value
            def read(self,n):return self.value.content[:n]
            def __enter__(self):return self
            def __exit__(self,*_):pass
        class Opener:
            def open(self,request,timeout):
                response=client.request(request.get_method(),urlsplit(request.full_url).path,headers=dict(request.header_items()),content=request.data)
                if response.status_code>=400:raise RuntimeError('Controlled provider rejection')
                return Response(response)
        monkeypatch.setattr(remote,'build_opener',lambda *_:Opener())
        public=platform.signer.public_document()['keys'][0]
        pin=digest(base64.b64decode(public['public_key_base64']))
        provider=RemoteSigner(replace(platform.settings,mode='production',signing_key=tmp_path/'api-has-no-key.pem',signer_endpoint='https://signer.test',signer_token=token,signer_public_key_sha256=pin))
        assert not hasattr(provider,'key') and not hasattr(provider,'signing_key')
        envelope=provider.envelope('release',manifest)
        assert json.loads(base64.b64decode(envelope['payload_base64']))==manifest
        assert provider.available()
        assert provider.policy_snapshot(False)['purpose']=='policy'
        with pytest.raises(RuntimeError):provider.envelope('release',{**manifest,'game_version':'unreviewed alteration'})
        with platform.sessions.begin() as db:
            row=db.get(Record,('release','test-release'));change(db,row,row.revision,row.data(),'verified')
        with pytest.raises(RuntimeError):provider.envelope('release',manifest)
        denied=client.post('/v1/sign',json={'purpose':'release','target_id':'test-release','payload_sha256':digest(canonical(manifest)),'request_id':'direct-unauthenticated'})
        assert denied.status_code==403
        assert client.post('/v1/sign',content=b'{"purpose":"release","purpose":"policy"}',headers={'Authorization':'Bearer '+token}).status_code==422
        with pytest.raises(RuntimeError):RemoteSigner(replace(platform.settings,signer_endpoint='https://signer.test',signer_token=token,signer_public_key_sha256='f'*64))


def test_reviewed_notice_catalogue_rejects_unknown_dependencies_and_text_tampering(tmp_path):
    libraries={'libnsa_bootstrap.so':'a'*64,'libnsa_2048.so':'b'*64,'libnsa_fifteen.so':'c'*64}
    result=bundle(libraries);index=json.loads(result['notices/index.json'])
    assert len([c for c in index['components'] if c['kind']=='maven'])==len(coordinates())==141
    assert all(component['texts'] for component in index['components'])
    for component in index['components']:
        for reference in component['texts']:assert digest(result['notices/'+reference['path']])==reference['sha256']
    with pytest.raises(ValueError,match='Unknown native'):bundle({'libunknown.so':'d'*64})
    lock=tmp_path/'gradle.lockfile';lock.write_text('example:unreviewed:1=releaseRuntimeClasspath\n')
    with pytest.raises(ValueError,match='new runtime dependency'):bundle(libraries,lock=lock)
    catalog=json.loads(CATALOG.read_text('utf-8'));first=next(iter(catalog['licenses'].values()));first['sha256']='f'*64
    altered=tmp_path/'catalog.json';altered.write_text(json.dumps(catalog))
    # Materialize exactly the reviewed text tree before the deliberate mismatch.
    import shutil
    shutil.copytree(CATALOG.parent/'texts',tmp_path/'texts')
    with pytest.raises(ValueError,match='text changed'):bundle(libraries,catalogue=altered)


def performance_inputs(tmp_path,source='android-frame-timeline',speed=1):
    conditions={'resolution':'1280x720','render_scale':1,'power_mode':'balanced','ambient_celsius':23,'charging':False,'cooling':'none'}
    plan={'scene_plan_id':'synthetic-scene','game_id':'original','release_id':'fixture-release','route':'Synthetic positive control for metric mathematics only.',
          'target_fps':30,'duration_seconds':1800,'present_source':source,'windows':{'cold':[0,120],'hot':[1680,1800]},'loading_exclusions':[], 'conditions':conditions}
    frozen=tmp_path/'frozen.json';freeze(plan,frozen,'2026-12-02T00:00:00Z')
    capture={name:'a'*64 for name in ('app_build_id','runtime_registry_sha256','driver_digest','manifest_sha256','profile_digest')}
    capture.update(game_id='original',release_id='fixture-release',app_version_code=4,runtime_slot_id='fixture-slot',driver_id='system',process_id=123,layer_name='synthetic-control',
                   present_source=source,conditions=conditions,started_at='2026-12-02T00:00:01Z',ended_at='2026-12-02T00:30:01Z',monotonic_start_ns='0',monotonic_end_ns='1800000000000')
    path=tmp_path/'capture.json';path.write_text(json.dumps(capture))
    frames=tmp_path/'frames.csv'
    with frames.open('w') as stream:
        stream.write('timestamp_ns,presented,source\n')
        for n in range(54001):stream.write(f'{round(n*1e9/30)},1,{source}\n')
    logic=tmp_path/'logic.csv';logic.write_text('wall_ns,game_seconds\n'+''.join(f'{n*1000000000},{n*speed}\n' for n in range(0,1801,30)))
    thermal=tmp_path/'thermal.csv';thermal.write_text('wall_ns,status,battery_celsius,cpu_khz,gpu_khz\n0,0,25,1000000,500000\n1800000000000,1,35,1000000,500000\n')
    return frozen,path,frames,logic,thermal


@pytest.mark.parametrize('source,speed,passes',[('android-frame-timeline',1,True),('vulkan-display-timing',.8,False),('software-buffer-handover',1,False)])
def test_reproducible_metrics_never_promote_handover_or_wrong_game_speed(tmp_path,source,speed,passes):
    files=performance_inputs(tmp_path,source,speed)
    report=assemble(*files,tmp_path/'evidence')
    assert report['performance_thresholds_passed'] is passes
    assert report['windows']['cold']['average_fps']==pytest.approx(30,rel=1e-5)
    assert report['windows']['hot']['game_speed_ratio']==pytest.approx(speed)
    assert report['acceptance']=='pending_human_review'
    for item in report['artifacts']:assert digest((tmp_path/'evidence'/item['path']).read_bytes())==item['sha256']
    with pytest.raises(ValueError,match='overwrite'):assemble(*files,tmp_path/'evidence')


def test_retroactive_scene_edit_and_missing_thermal_or_logic_are_rejected(tmp_path):
    files=performance_inputs(tmp_path)
    frozen=json.loads(files[0].read_text());frozen['plan']['loading_exclusions']=[{'start_seconds':0,'end_seconds':100,'reason':'Post-hoc cherry-picking'}]
    files[0].write_text(json.dumps(frozen))
    with pytest.raises(ValueError,match='changed'):assemble(*files,tmp_path/'invalid')
    assert not (tmp_path/'invalid').exists()


@pytest.mark.parametrize('missing',['logic','thermal','frames'])
def test_incomplete_measured_windows_do_not_produce_an_evidence_bundle(tmp_path,missing):
    files=performance_inputs(tmp_path)
    if missing=='logic':files[3].write_text('wall_ns,game_seconds\n0,0\n30000000000,30\n')
    elif missing=='thermal':files[4].write_text('wall_ns,status,battery_celsius,cpu_khz,gpu_khz\n0,0,25,1000000,500000\n')
    else:
        rows=files[2].read_text().splitlines();files[2].write_text('\n'.join([rows[0],*(row for row in rows[1:] if int(row.split(',')[0])<=1770*10**9)])+'\n')
    with pytest.raises(ValueError,match='Logic speed|thermal states|Incomplete frozen'):assemble(*files,tmp_path/'incomplete')
    assert not (tmp_path/'incomplete').exists()


def test_actual_nvn_source_tags_and_raw_integer_clock_are_required(tmp_path):
    source=tmp_path/'native.tsv';exact=18014398509481987
    source.write_text(f'# actual native field format\nframe\tname\tvalue\n1\t@pres_monotonic_ns\t{exact}\n1\t@pres_source\t2.000\n2\t@pres_monotonic_ns\t{exact+33333333}\n2\t@pres_source\t2.000\n')
    output=tmp_path/'frames.csv';assert import_nvn(source,output)==2
    assert str(exact) in output.read_text() and 'vulkan-display-timing' in output.read_text()
    source.write_text(source.read_text().replace('2.000','1.000'))
    with pytest.raises(ValueError,match='fallback'):import_nvn(source,tmp_path/'rejected.csv')
    assert not (tmp_path/'rejected.csv').exists() and not list(tmp_path.glob('.frames-*'))
    assert import_nvn(source,tmp_path/'approx.csv',True)==2
    assert 'software-buffer-handover' in (tmp_path/'approx.csv').read_text()
    source.write_text('frame\tname\tvalue\n1\t@pres_at_ms\t33.333\n')
    with pytest.raises(ValueError,match='legacy TSV'):import_nvn(source,tmp_path/'legacy.csv')


def test_production_backup_has_only_pinned_signer_identity_and_never_reads_a_key(system,tmp_path,monkeypatch):
    platform,_,_=system
    key=tmp_path/'escrow.key';key.write_bytes(b'e'*32)
    def snapshot(settings,destination):destination.write_bytes(b'synthetic postgres dump');return 'postgresql',[]
    monkeypatch.setattr(hall_backup,'snapshot',snapshot)
    import boto3
    class Objects:
        def get_bucket_versioning(self,**_):return {'Status':'Enabled'}
    monkeypatch.setattr(boto3,'client',lambda *a,**kw:Objects())
    settings=replace(platform.settings,mode='production',signing_key=tmp_path/'api-never-has-key.pem',signer_public_key_sha256='a'*64)
    archive=tmp_path/'production.backup';hall_backup.backup(settings,archive,key)
    result=hall_backup.restore_extract(archive,tmp_path/'restored',key)
    assert result['independent_signer_restore_required'] is True
    assert not (tmp_path/'restored/private/signing-key.pem').exists()
    metadata=json.loads((tmp_path/'restored/backup-manifest.json').read_text())
    assert metadata['signer_identity']['public_key_sha256']=='a'*64 and metadata['signing_mode']=='independent_signer'

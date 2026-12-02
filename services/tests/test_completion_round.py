"""Real HTTP/SQLite regressions; synthetic fixtures are never device acceptance."""
import base64
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
import time
import uuid
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select, func
from catalog.auth import Actor
from catalog.contracts import validate
from catalog.crypto import canonical, digest
from catalog.db import Record, CatalogueEntry, OperationalCounter, change, create
from catalog.regions import assertion
from catalog.catalogue_query import snapshot_for, purge_expired_snapshots, SnapshotCapacity
from catalog.metrics import accept, summary, reap
from catalog.operations_health import probe, alerts
from signing.main import SignerSettings, create_signer_app
from test_distribution import release, bootstrap, call, upload


def auth(token, **extra): return {'Authorization': 'Bearer ' + token, **extra}


def grant(platform, client, token, manifest, **extra):
    context = {'app_version_code': 1, 'runtime_registry_sha256': 'd' * 64, 'release_ids': ['test-release'],
               'capability': {'api_level': 31, 'abi': 'arm64-v8a'}}
    response = client.post('/v1/compatibility/evaluate', json=context, headers=auth(token, **extra, **{'Idempotency-Key':uuid.uuid4().hex}))
    assert response.is_success, response.text
    body = {'release_id':'test-release','manifest_sha256':digest(canonical(manifest)), 'object_id':manifest['archive']['object_id'],
            'app_version_code':1,'runtime_registry_sha256':'d'*64,'capability_context_id':response.json()['capability_context_id'],'experimental_acknowledged':True}
    response = client.post('/v1/download-sessions',json=body,headers=auth(token, **extra, **{'Idempotency-Key':uuid.uuid4().hex}))
    assert response.is_success, response.text
    return response.json()


def test_manifest_admission_and_existing_unlisted_grant(system, tmp_path):
    platform, client, _ = system; manifest,_ = release(system,tmp_path)
    token = bootstrap(platform,client,True); other=bootstrap(platform,client,True)
    held=grant(platform,client,token,manifest)
    with platform.sessions.begin() as db:
        published=db.get(Record,('release','test-release'))
        candidate={**published.data(),'release_id':'unpublished-candidate'};candidate.pop('published_at',None)
        create(db,'release','unpublished-candidate',candidate,published.owner,'approved')
        create(db,'manifest','unpublished-candidate',{**manifest,'release_id':'unpublished-candidate'},state='verified')
        change(db,published,published.revision,published.data(),'unlisted')
    assert client.get('/v1/releases/unpublished-candidate/manifest',headers=auth(token)).status_code==404
    assert client.get('/v1/releases/test-release/manifest',headers=auth(token)).is_success
    assert client.get('/v1/releases/test-release/manifest',headers=auth(other)).status_code==404
    assert client.get(held['url']).is_success
    with platform.sessions.begin() as db:
        row=db.get(Record,('release','test-release'));change(db,row,row.revision,row.data(),'blocked')
    assert client.get(held['url']).status_code==403
    assert client.get('/v1/releases/test-release/manifest',headers=auth(token)).status_code==404


def test_region_is_an_authenticated_edge_fact_and_existing_urls_recheck_it(system,tmp_path):
    platform,client,tokens=system;manifest,_=release(system,tmp_path)
    platform.settings=replace(platform.settings,region_assertion_secret=b'region-test-secret-'*3)
    token=bootstrap(platform,client,True); other=bootstrap(platform,client,True)
    with platform.sessions.begin() as db:
        rights=db.get(Record,('rights','rights-1'));change(db,rights,rights.revision,{**rights.data(),'regions':['TW']})
    assert client.get('/v1/catalogue',headers=auth(token)).json()['items']==[]
    signed=assertion(platform.settings.region_assertion_secret,'Bearer '+token,'TW')
    headers=auth(token,**{'X-NSA-Region-Assertion':signed})
    # A changed rights revision needs an explicit new exact-fact review/publication.
    assert client.get('/v1/releases/test-release/manifest',headers=headers).status_code==403
    current=call(client,tokens['reviewer'],'/admin/v1/releases/test-release').json()
    reviewed=call(client,tokens['reviewer'],'/admin/v1/releases/test-release/reviews',
        {'expected_revision':current['revision'],'verdict':'approve','reason':'Independently review the changed region restriction.','evidence_ids':[]})
    assert reviewed.is_success,reviewed.text
    assert call(client,tokens['editor'],'/admin/v1/releases/test-release/publish',
        {'expected_revision':reviewed.json()['revision'],'reason':'Republish the independently reviewed restricted region.'}).is_success
    assert len(client.get('/v1/catalogue',headers=headers).json()['items'])==1
    assert client.get('/v1/catalogue',headers=auth(other,**{'X-NSA-Region-Assertion':signed})).status_code==403
    assert client.get('/v1/catalogue',headers=auth(token,**{'X-NSA-Region-Assertion':signed+'tampered'})).status_code==403
    wrong=assertion(platform.settings.region_assertion_secret,'Bearer '+token,'US')
    assert client.get('/v1/catalogue',headers=auth(token,**{'X-NSA-Region-Assertion':wrong})).json()['items']==[]
    held=grant(platform,client,token,manifest,**{'X-NSA-Region-Assertion':signed})
    assert client.get(held['url']).is_success
    with platform.sessions.begin() as db:
        rights=db.get(Record,('rights','rights-1'));change(db,rights,rights.revision,{**rights.data(),'regions':['US']})
    assert client.get(held['url']).status_code==403


def test_shared_snapshots_refresh_on_generation_and_enforce_budget_before_insert(system,tmp_path):
    platform,client,tokens=system;release(system,tmp_path)
    one,two=bootstrap(platform,client,True),bootstrap(platform,client,True)
    first=client.get('/v1/catalogue',headers=auth(one)).json();second=client.get('/v1/catalogue',headers=auth(two)).json()
    assert first['snapshot_id']==second['snapshot_id']
    with platform.sessions.begin() as db:
        game=db.get(Record,('game','test-game'));change(db,game,game.revision,{**game.data(),'name':'A freshly edited game'})
    current=client.get('/v1/catalogue',headers=auth(one)).json()
    assert current['snapshot_id']!=first['snapshot_id'] and current['items'][0]['name']=='A freshly edited game'
    assert current['items'][0]['compatibility']['status']=='unverified'
    with platform.sessions.begin() as db:
        before=db.scalar(select(func.count()).select_from(CatalogueEntry))
        with pytest.raises(SnapshotCapacity):snapshot_for(db,Actor('new',set(),{'internal_content'},True), 'freshly','',replace(platform.settings,snapshot_payload_bytes=1))
        assert db.scalar(select(func.count()).select_from(CatalogueEntry))==before
        old=db.get(Record,('catalogue_snapshot',first['snapshot_id']));change(db,old,old.revision,{**old.data(),'expires':int(time.time())-1})
        purge_expired_snapshots(db,time.time())
        assert db.get(Record,('catalogue_snapshot',first['snapshot_id'])) is None
        assert db.scalar(select(func.count()).select_from(CatalogueEntry).where(CatalogueEntry.snapshot_id==first['snapshot_id']))==0


def test_concurrent_installations_share_one_materialized_snapshot(system,tmp_path):
    platform,_,_=system;release(system,tmp_path)
    def fetch(n):
        with platform.sessions.begin() as db:return snapshot_for(db,Actor('client-'+str(n),set(),{'internal_content'},True),'','',platform.settings)['snapshot_id']
    with ThreadPoolExecutor(max_workers=4) as pool:ids=list(pool.map(fetch,range(8)))
    assert len(set(ids))==1


def test_verified_evidence_is_bound_to_apk_registry_runtime_and_effective_driver(system,tmp_path):
    platform,client,tokens=system;manifest,_=release(system,tmp_path);token=bootstrap(platform,client,True)
    artifact=upload(client,tokens['editor'],b'Synthetic reviewed test evidence, not physical gameplay.','evidence')
    capability={'api_level':31,'abi':'arm64-v8a','gpu_family':'adreno','gpu_driver_digest':'e'*64,'page_size_bytes':4096}
    evidence={'evidence_id':'exact-fixture','release_id':'test-release','app_build_id':'a'*64,'app_version_code':1,'runtime_registry_sha256':'d'*64,
              'runtime_slot_id':'test-slot','driver_id':'system','driver_digest':'e'*64,'capability':capability,'duration_seconds':1800,'result':'verified',
              'evidence_object_ids':[artifact['object_id']],'save_reload_passed':True,'input_passed':True,'average_fps':30,'frame_p95_ms':34,'low1_fps':29,
              'game_speed_ratio':1,'target_fps':30,'scene_plan_id':'synthetic-plan','scene_plan_sha256':'c'*64}
    recorded=call(client,tokens['editor'],'/admin/v1/compatibility-evidence',evidence)
    assert recorded.is_success,recorded.text
    body={'app_version_code':1,'app_build_id':'a'*64,'runtime_registry_sha256':'d'*64,'release_ids':['test-release'],'capability':capability,
          'runtime_bindings':[{'runtime_slot_id':'test-slot','driver_id':'system','driver_digest':'e'*64}]}
    def status(value):
        response=call(client,token,'/v1/compatibility/evaluate',value);assert response.is_success,response.text
        return response.json()['evaluations'][0]['compatibility']['status']
    assert status(body)=='verified'
    for changed in ({'app_build_id':'f'*64},{'app_version_code':2},{'runtime_registry_sha256':'f'*64},{'runtime_bindings':[]},
                    {'runtime_bindings':[{'runtime_slot_id':'test-slot','driver_id':'system','driver_digest':'f'*64}]}):
        assert status({**body,**changed})=='unverified'
    bad={**evidence,'evidence_id':'unapproved-driver','driver_id':'other'}
    assert call(client,tokens['editor'],'/admin/v1/compatibility-evidence',bad).status_code==422


def test_app_update_requires_independent_candidate_review_and_exact_refetch(system):
    platform,client,tokens=system;apk=upload(client,tokens['editor'],b'Synthetic APK fixture for control-plane testing.','app_apk')
    metadata={'update_schema':1,'application_id':'org.nsa.hall','version_code':4,'version_name':'0.4.0','channel':'official','min_api':31,'abis':['arm64-v8a'],
              'apk':apk,'signing_certificate_sha256':'a'*64,'release_notes':'Controlled test candidate.','published_at':'2026-12-02T00:00:00Z'}
    assert call(client,tokens['editor'],'/admin/v1/app-updates',{'reason':'Publish without independent approval should fail.','metadata':metadata}).status_code==404
    made=call(client,tokens['editor'],'/admin/v1/app-update-candidates',{'reason':'Prepare a controlled App update candidate.','metadata':metadata})
    assert made.is_success,made.text
    target=made.json()['target_id'];review={'expected_revision':made.json()['revision'],'reason':'Review this immutable APK and metadata independently.','verdict':'approve','evidence_ids':[]}
    assert call(client,tokens['editor'],'/admin/v1/app-update-candidates/'+target+'/reviews',review).status_code==403
    assert call(client,tokens['reviewer'],'/admin/v1/app-update-candidates/'+target+'/reviews',review).is_success
    published=call(client,tokens['editor'],'/admin/v1/app-updates',{'reason':'Publish the independently reviewed candidate.','metadata':metadata});assert published.is_success,published.text
    token=bootstrap(platform,client,False)
    query='?application_id=org.nsa.hall&app_version_code=1&channel=official&abi=arm64-v8a&api_level=31'
    response=client.get('/v1/app-update'+query+'&version_code=4',headers=auth(token));assert response.is_success,response.text
    assert json.loads(base64.b64decode(response.json()['payload_base64']))==metadata
    assert client.get('/v1/app-update'+query+'&version_code=5',headers=auth(token)).status_code==204
    page=client.get('/admin/v1/app-update-candidates',headers=auth(tokens['reviewer'])).json();validate(page,'operations-extension.schema.json#/$defs/AppUpdateCandidatePage')
    audit=client.get('/admin/v1/audit',headers=auth(tokens['reviewer'])).json();validate(audit,'domain.schema.json#/$defs/AuditPage')
    assert all(row['created_at']==row['occurred_at'] for row in audit['items'])


def test_consent_dedup_retention_grouped_metrics_and_counter_scope(system,tmp_path):
    platform,client,_=system;release(system,tmp_path);token=bootstrap(platform,client,True)
    event={'event_id':uuid.uuid4().hex,'attempt_id':uuid.uuid4().hex,'category':'launch','outcome':'started','release_id':'test-release','game_id':'test-game',
           'app_version_code':4,'app_build_id':'a'*64,'device_bucket':'31-32:adreno:6to8:4k','occurred_at':'2026-12-02T00:00:00Z'}
    from datetime import datetime,timezone
    event['occurred_at']=datetime.now(timezone.utc).isoformat().replace('+00:00','Z')
    batch={'consent':True,'consent_version':'usage-v1','events':[event]}
    assert call(client,token,'/v1/observations',{**batch,'consent':False}).status_code==422
    first=call(client,token,'/v1/observations',batch);assert first.is_success,first.text
    assert first.json()['accepted']==1
    second=call(client,token,'/v1/observations',batch);assert second.json()['duplicates']==1
    conflict=call(client,token,'/v1/observations',{**batch,'events':[{**event,'outcome':'succeeded'}]})
    assert conflict.is_success and conflict.json()['discarded']==1 and conflict.json()['accepted']==0
    with platform.sessions.begin() as db:
        actor=Actor('operator',{'oncall'},set(),all_games=True)
        result=summary(db,actor)
        assert result['all_user_rate_available'] is False and sum(r['count'] for r in result['rows'] if r['source']=='consented-client')==1
        sample=db.scalar(select(Record).where(Record.kind=='observation'))
        change(db,sample,sample.revision,{**sample.data(),'retention_until':int(time.time())-1});reap(db,time.time())
        assert db.scalar(select(func.count()).select_from(Record).where(Record.kind=='observation'))==0


def test_small_origin_probe_checks_hash_range_and_persists_alert_state(system):
    platform,client,tokens=system;data=b'controlled probe data '*64
    artifact=upload(client,tokens['editor'],data,'health_probe');platform.settings=replace(platform.settings,delivery_probe_object_id=artifact['object_id'])
    def fetch(url,headers):
        response=client.get(url,headers=headers);return response.status_code,dict(response.headers),response.content
    assert probe(platform,fetch)['state']=='healthy'
    with platform.sessions.begin() as db:
        old=db.get(Record,('delivery_probe','latest'));change(db,old,old.revision,{**old.data(),'observed_at':0})
    def broken(url,headers):return 200,{'ETag':'"wrong"'},b'wrong bytes'
    assert probe(platform,broken)['state']=='failed'
    with platform.sessions.begin() as db:
        old=db.get(Record,('delivery_probe','latest'));change(db,old,old.revision,{**old.data(),'observed_at':0})
    assert probe(platform,broken)['consecutive_failures']==2
    alerts(platform)
    with platform.sessions() as db:assert db.get(Record,('operational_alert','delivery_probe_failure')).state=='open'

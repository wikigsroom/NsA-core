"""Pure projection and route matching; no engine, DB, service, key or handler call."""
from pathlib import Path
from datetime import datetime,timezone
import json,sys,unicodedata,hashlib
from urllib.parse import quote,unquote
root=next(parent for parent in Path(__file__).resolve().parents
          if (parent/'services/catalog/db.py').is_file() and (parent/'docs/product/data/requirements.json').is_file())
out=Path(__file__).parent
sys.path[:0]=[str(root/'services'),str(root)]
from catalog.db import projection
from catalog.contracts import OPENAPI
from starlette.routing import Route,Match

def normalized(value):return unicodedata.normalize('NFKC',value).casefold().strip()
samples=[{'name':'FOO','aliases':['BAR']},{'name':'ＦＯＯ','aliases':['ＢＡＲ']},{'name':'Example','aliases':['ＡＬＩＡＳ']},
         {'name':'Cafe\u0301','aliases':[]}]
projection_rows=[]
for source in samples:
 actual=projection('game','synthetic',source)['search_text']
 expected=' '.join([normalized(source['name']),*(normalized(x) for x in source['aliases'])])
 projection_rows.append({'synthetic_input':source,'actual_production_search_text':actual,'required_nfkc_text':expected,'equal':actual==expected})
assert projection_rows[0]['equal'] and not all(r['equal'] for r in projection_rows)

async def never_execute(request):raise AssertionError('No endpoint must be invoked')
role_paths=[path for path in OPENAPI['paths'] if 'roles' in path.split('/') and '{' in path]
assert len(role_paths)==2,role_paths
matches=[]
for path in role_paths:
 field=path.split('{',1)[1].split('}',1)[0]
 method=next(m.upper() for m in OPENAPI['paths'][path] if m.lower() in {'put','patch','post'})
 route=Route(path,never_execute,methods=[method])
 for subject in ['staff-demo','URN:Reviewer-A','issuer/team-a','auth0|abc']:
  encoded=path.replace('{'+field+'}',quote(subject,safe=''))
  decoded=unquote(encoded)
  match,child=route.matches({'type':'http','path':decoded,'root_path':'','method':method})
  matches.append({'path':path,'synthetic_subject':subject,'encoded_path':encoded,'decoded_asgi_path':decoded,'match':match.name,
                  'handler_invoked':False})
  assert (match==Match.NONE) if '/' in subject else (match==Match.FULL)
record={'probe_schema':1,'source_revision':'e0de62874c0b531a95901fbffb4ae9bc220d6264','checked_at_utc':datetime.now(timezone.utc).isoformat(),
 'kind':'read_only_pure_projection_and_framework_route_matching','database_engine_created':False,'database_mutation':False,
 'service_started':False,'keys_loaded_or_created':False,'signatures_requested':False,'network_or_device_used':False,
 'projection':projection_rows,'route_matching':matches,
 'initial_harness_correction':'The first harness selected only paths ending in /roles and omitted the legacy /roles/{subject_id} route; its own route-count assertion failed. The selector now uses both actual OpenAPI paths. No endpoint was invoked in either attempt.',
 'limits':['Projection calls actual production projection(), not the complete SQL catalogue or Android search.','Route patterns come from merged current OpenAPI and use the pinned Starlette router against an explicitly decoded ASGI path.','No real endpoint, request validation, authentication, authorization, proxy or production route was executed.','Passing safe-subject route matching does not prove a complete administrative request is accepted.','These probes are not phone, deployment or gameplay acceptance.']}
record['probe_source_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
(out/'readonly-probes-result.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n','utf-8',newline='\n')
print(json.dumps({'projection_cases':len(projection_rows),'nfkc_mismatches':sum(not r['equal'] for r in projection_rows),
 'role_route_patterns':len(role_paths),'route_match_cases':len(matches),'slash_subjects_matched':sum(r['match']=='FULL' for r in matches if '/' in r['synthetic_subject']),
 'database_engine_created':False,'handler_invoked':False,'signing_or_network':False},ensure_ascii=False,indent=2))

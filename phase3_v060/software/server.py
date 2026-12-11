"""Local shared API. Original replay database is read-only; field evidence is separate."""
import os, json, sqlite3, hashlib, secrets, threading, re, time
from pathlib import Path
from datetime import datetime, timezone
from contextlib import closing
from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Header, BackgroundTasks, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel
from ai_engine import infer, CHECKPOINTS, sha, read_image
ROOT=Path(os.environ.get('ENERGY_ROOT',Path(__file__).resolve().parent.parent)).resolve()
SOURCE=ROOT/'results/F4_01_digital_twin'; TWIN=SOURCE/'digital_twin.sqlite'; RUNTIME=Path(os.environ.get('ENERGY_RUNTIME',ROOT/'software_runtime')).resolve(); RUNTIME.mkdir(parents=True,exist_ok=True); MEDIA=RUNTIME/'media';MEDIA.mkdir(exist_ok=True)
DB=RUNTIME/'field_evidence.sqlite'; TOKEN=os.environ.get('ENERGY_TOKEN',''); LOCK=threading.Lock();MAX=50*1024*1024
REPORT=json.loads((SOURCE/'F4_01_report.json').read_text(encoding='utf-8')); assert REPORT['status']=='passed' and sha(TWIN)==REPORT['outputs']['digital_twin.sqlite'], 'F4_01 source mismatch'
def db():
 c=sqlite3.connect(DB,timeout=30);c.row_factory=sqlite3.Row;return c
def twin():
 c=sqlite3.connect(TWIN.as_uri()+'?mode=ro',uri=True);c.row_factory=sqlite3.Row;return c
with closing(db()) as c,c:
 c.execute('CREATE TABLE IF NOT EXISTS evidence(id TEXT PRIMARY KEY, metadata TEXT NOT NULL, digest TEXT NOT NULL, path TEXT NOT NULL, status TEXT NOT NULL, result TEXT, error TEXT, received_at TEXT NOT NULL)')
 c.execute("UPDATE evidence SET status='interrupted',error='Server restarted; retry from history' WHERE status IN ('queued','processing')")
app=FastAPI(title='Energy SA shared research API',version='0.3.4')
@app.middleware('http')
async def protect(request:Request,call_next):
 if request.url.path.startswith('/api/') or request.url.path=='/health':
  if TOKEN:
   if not secrets.compare_digest(request.headers.get('Authorization',''),'Bearer '+TOKEN):return JSONResponse({'detail':'Unauthorized'},401)
  elif request.client is None or request.client.host not in ('127.0.0.1','::1','testclient'):
   return JSONResponse({'detail':'Remote API disabled without ENERGY_TOKEN'},403)
 return await call_next(request)
@app.get('/health')
def health():
 return {'service':'energy-sa','status':'ok','version':'0.3.4','modules':{m:('checkpoint_present_not_inference_tested' if (ROOT/r).is_file() else 'checkpoint_missing') for m,(r,h) in {**CHECKPOINTS,'tracking':CHECKPOINTS['detection']}.items()},'device':os.environ.get('ENERGY_DEVICE','cpu'),'twin_mode':'simulation_replay','flight_authorized':0}
@app.get('/api/v1/twin')
def get_twin(sim_min:float=60):
 if not 0<=sim_min<=10000:raise HTTPException(422,'Invalid simulation clock')
 with closing(twin()) as c:
  rows=[dict(x) for x in c.execute('SELECT a.*, m.start_min,m.completion_min,m.uav_id FROM asset a LEFT JOIN mission m ON a.scenario_id=m.scenario_id ORDER BY a.asset_id')]
  counts={s:0 for s in ['deferred','pending','in_progress','simulated_completed']}
  for a in rows:
   s='deferred' if not a['feasible'] else 'simulated_completed' if sim_min>=a['completion_min'] else 'in_progress' if sim_min>=a['start_min'] else 'pending';a['state']=s;counts[s]+=1
   a.pop('version',None);a.pop('updated_sim_min',None)
  return {'mode':'simulation_replay','sim_min':sim_min,'counts':counts,'assets':rows,'flight_authorized':0,'configuration':'F3_03 Risk / 8 UAV','source_sha256':REPORT['outputs']['digital_twin.sqlite']}
def receipt(row,full=True):
 return {'evidence_id':row['id'],'accepted':True,'inference_status':row['status'],'metadata':json.loads(row['metadata']),'sha256':row['digest'],'received_at':row['received_at'],'result':json.loads(row['result']) if full and row['result'] else None,'error':row['error'],'association_verified':False,'flight_authorized':False}
def get_row(id):
 with closing(db()) as c:return c.execute('SELECT * FROM evidence WHERE id=?',(id,)).fetchone()
@app.get('/api/v1/inspections/{id}')
def get_inspection(id:str):
 r=get_row(id)
 if r is None:raise HTTPException(404,'Unknown evidence ID')
 return receipt(r)
@app.get('/api/v1/inspections/{id}/original')
def original(id:str):
 r=get_row(id)
 if r is None:raise HTTPException(404,'Unknown evidence ID')
 return FileResponse(MEDIA/r['path'],media_type=json.loads(r['metadata'])['mime'])
@app.get('/api/v1/inspections/{id}/video')
def annotated_video(id:str):
 r=get_row(id)
 if r is None or r['status']!='completed':raise HTTPException(404,'Video not ready')
 v=json.loads(r['result'] or '{}');name=v.get('annotated_video');expected=Path(r['path']).stem+'_tracked.mp4'
 if name!=expected or not (MEDIA/expected).is_file():raise HTTPException(404,'Annotated video unavailable')
 return FileResponse(MEDIA/expected,media_type='video/mp4',filename=expected)
@app.get('/api/v1/inspections')
def history():
 with closing(db()) as c:return [receipt(r,False) for r in c.execute('SELECT * FROM evidence ORDER BY received_at DESC LIMIT 200')]
def process(id):
 with LOCK:
  row=get_row(id)
  if row is None or row['status']!='queued':return
  with closing(db()) as c,c:c.execute("UPDATE evidence SET status='processing' WHERE id=?",(id,))
  try:
   m=json.loads(row['metadata']); result=infer(ROOT,m['mode'],MEDIA/row['path'],m['mime']); payload=json.dumps(result,allow_nan=False);status='completed';err=None
  except Exception as exc:payload=None;status='failed';err=f'{type(exc).__name__}: {str(exc)[:500]}'
  with closing(db()) as c,c:c.execute('UPDATE evidence SET status=?,result=?,error=? WHERE id=?',(status,payload,err,id))
@app.post('/api/v1/inspections')
def inspect(background_tasks:BackgroundTasks,metadata:str=Form(...),media:UploadFile=File(...),idempotency_key:str|None=Header(None)):
 try:m=json.loads(metadata)
 except ValueError:raise HTTPException(400,'Invalid metadata JSON')
 if not isinstance(m,dict) or len(metadata)>20000:raise HTTPException(400,'Invalid metadata')
 id=m.get('id');mode=m.get('mode');mime=m.get('mime','')
 if not isinstance(id,str) or not re.fullmatch(r'[A-Za-z0-9_-]{16,80}',id) or id!=idempotency_key:raise HTTPException(400,'Invalid evidence ID or idempotency key')
 if mode not in ('detection','tracking','segmentation','solar'):raise HTTPException(400,'Unsupported AI mode')
 allowed={'image/jpeg':'.jpg','image/png':'.png','image/webp':'.webp','video/mp4':'.mp4','video/webm':'.webm','video/quicktime':'.mov'}
 if mime not in allowed or (mode=='tracking')!=mime.startswith('video/'):raise HTTPException(415,'Use a photo for detection/segmentation/solar, video for tracking')
 raw=media.file.read(MAX+1)
 if not raw or len(raw)>MAX:raise HTTPException(413,'Media limit: 50 MB')
 digest=hashlib.sha256(raw).hexdigest()
 if m.get('sha256') not in (None,digest) or m.get('size')!=len(raw):raise HTTPException(400,'Media hash or size mismatch')
 try:canonical=json.dumps(m,sort_keys=True,ensure_ascii=False,allow_nan=False)
 except (TypeError,ValueError):raise HTTPException(400,'Non-finite or invalid metadata')
 # SQLite transaction serializes competing IDs; media is durably stored before ACK.
 with closing(db()) as c,c:
  c.execute('BEGIN IMMEDIATE');old=c.execute('SELECT * FROM evidence WHERE id=?',(id,)).fetchone()
  if old:
   if old['digest']!=digest or old['metadata']!=canonical:raise HTTPException(409,'Conflicting evidence ID')
   if old['status'] in ('failed','interrupted'):
    c.execute("UPDATE evidence SET status='queued',error=NULL WHERE id=?",(id,));background_tasks.add_task(process,id)
   return receipt(c.execute('SELECT * FROM evidence WHERE id=?',(id,)).fetchone())
  name=id+allowed[mime];path=MEDIA/name;tmp=path.with_suffix(path.suffix+'.tmp')
  try:
   with tmp.open('wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
   if mime.startswith('image/'):
    try:read_image(tmp)
    except Exception:raise HTTPException(415,'Invalid or oversized image')
   else:
    if not (raw[:4]==b'\x1a\x45\xdf\xa3' or raw[4:8]==b'ftyp'):raise HTTPException(415,'Unsupported video container')
   os.replace(tmp,path)
   c.execute('INSERT INTO evidence VALUES(?,?,?,?,?,?,?,?)',(id,canonical,digest,name,'queued',None,None,datetime.now(timezone.utc).isoformat()))
  finally:tmp.unlink(missing_ok=True)
  r=receipt(c.execute('SELECT * FROM evidence WHERE id=?',(id,)).fetchone())
 background_tasks.add_task(process,id);return r
from knowledge import context as build_context, analytics, priority
from hybrid import computed, options, interpret
@app.get('/api/v1/analytics')
def research_analytics():
 return {'source':'F3_04','rows':analytics(),'mode':'simulation','flight_authorized':0}
@app.get('/api/v1/priorities')
def research_priorities():
 return {'source':'F3_01','rows':[{k:r[k] for k in ('asset_id','synthetic_criticality','synthetic_alert_strength','priority_rank')} for r in priority()]}
@app.get('/api/v1/provenance')
def provenance(asset_id:str):
 with closing(twin()) as c:
  return [dict(r) for r in c.execute('SELECT p.* FROM provenance p JOIN asset a ON p.scenario_id=a.scenario_id WHERE a.asset_id=?',(asset_id,))]
@app.get('/api/v1/context')
def grounded_context(sim_min:float=60):
 with closing(db()) as c:
  records=[receipt(r) for r in c.execute("SELECT * FROM evidence WHERE status='completed' ORDER BY received_at DESC LIMIT 8")]
 return build_context(get_twin(sim_min),records)
class Question(BaseModel):
 question:str
 sim_min:float=60
 intent:str="auto"
def resolve_intent(q):
 if q.intent!='auto':return q.intent
 text=q.question.lower()
 # Scope guards precede generic keyword routing. Explicit modes remain supported.
 if (re.search(r'\b(real(?:[- ]world)?|actual|live|field|physical)\b',text) and re.search(r'\b(uavs?|drones?|flights?|missions?|deployments?|telemetry)\b',text)) or re.search(r'\b(actual|real)\s+(volcanic\s+)?eruption\b',text) and re.search(r'\b(missions?|flights?|deployments?)\b',text):return 'limitations'
 if any(w in text for w in ('authorize','currently flying','real energy infrastructure')):return 'limitations'
 # Absolute/current electrical output is not measured by this prototype.
 if re.search(r'\b(megawatts?|kilowatts?|mw|kw|mwh|kwh)\b|\b(?:power|electricity|electrical|energy)\s+(?:loss|output|generation|production|supply|consumption)\b',text) and (re.search(r'\b(actual|real|live|measured|today|current|now|currently)\b',text) or re.search(r'\b(megawatts?|kilowatts?|mw|kw|mwh|kwh)\b',text)):return 'unavailable'
 if re.search(r'\b(uploaded|uploads?|archive|images?|photos?|videos?|segmentation|tracking)\b|\binspection\s+(?:evidence|records?|results?)\b|\bvisual\s+(?:evidence|inspections?)\b|ash causation|damage',text):return 'inspection'
 for mode,words in [('analytics',('fifo','alert-based','scheduling','compare','performance','coverage','latency','monte carlo')),('weather',('defer','endurance','weather')),('priority',('priorit','which asset','next','verification','verify','inspect'))]:
  if any(w in text for w in words):return mode
 return 'summary' 
CONTRACTS={
 'summary':'Summarize infrastructure verification readiness, not electrical output. Report observation minute, candidate and feasible counts, all four states, and deferral breakdown; interpret the main bottleneck. Cite [F4_01].',
 'priority':'List all supplied pending rows, IDs and scores. Explain the formula and alert strength versus criticality; defer_reason none means no modeled deferral, not the priority reason. Equal scores are ties. Cite [F3_01_F4_01_PENDING].',
 'weather':'Report total deferred and weather/endurance counts. Distinguish flight-duration feasibility from observation clock. Do not infer exact flight limit or weather thresholds if absent. Cite [F4_01].',
 'analytics':'Compare all three policies on completed missions, high-alert coverage, risk-weighted coverage and risk-weighted latency. Coverage values are percent in the supplied table; latency is minutes. Explain throughput versus priority coverage and fixed-scenario limitations. Cite [F3_04].',
 'inspection':'Explain what the uploaded records support and what they cannot establish; no verified asset association or ash causation. Cite [UPLOAD_ARCHIVE].',
 'limitations':'State the modeled fleet size and simulated active/idle counts, if supplied. No real flight confirmation, no live telemetry, no flight authorization. Cite [F4_01] and [LIMITATIONS].'}
def copilot_evidence(q):
 snapshot=get_twin(q.sim_min)
 assets=snapshot['assets']
 counts=snapshot['counts']
 active_ids=sorted({str(a['uav_id']) for a in assets if a['state']=='in_progress' and a.get('uav_id') is not None})
 summary={'sim_min':q.sim_min,'candidate_assets':len(assets),'feasible_missions':sum(bool(a['feasible']) for a in assets),'counts':counts,'defer_reasons':{reason:sum(a['state']=='deferred' and a.get('defer_reason')==reason for a in assets) for reason in sorted({str(a.get('defer_reason')) for a in assets if a['state']=='deferred'})},'configuration':snapshot['configuration'],'source_sha256':snapshot['source_sha256'],'mode':'simulation_replay','modeled_fleet_size':8,'simulated_active_uavs':len(active_ids),'simulated_idle_uavs':8-len(active_ids)}
 evidence={'F4_01':summary,'LIMITATIONS':{'simulation_only':True,'flight_authorized':False,'uploads_association_verified':False,'city_ash_concentration_measured':False,'risk_is_ordinal_not_failure_probability':True}}
 question=q.question.lower()
 mode=resolve_intent(q)
 if mode=='priority':
  pending=sorted((a for a in assets if a['feasible']==1 and a['state']=='pending'),key=lambda a:(-float(a['risk']),a['asset_id']))
  meta={r['asset_id']:r for r in priority()}
  fields=('asset_id','asset_type','risk','state','feasible','start_min','defer_reason')
  evidence['F3_01_F4_01_PENDING']={'eligible_count':len(pending),'ranking':'Descending ordinal risk; equal scores are ties; asset ID is display tie-break only','score_definition':'alert strength * (0.5 + 0.5 * criticality)','rows':[{**{k:a.get(k) for k in fields},**{k:meta.get(a['asset_id'],{}).get(k) for k in ('synthetic_criticality','synthetic_alert_strength')}} for a in pending[:5]]}
 if mode=='analytics':
  fleets=[int(x) for x in re.findall(r'\b(4|8|16)\s*(?:uavs?|drones?)',question)] or [8]
  horizons=[int(x) for x in re.findall(r'\b(20|60|120)[ -]*(?:minutes?|min)\b',question)] or [60]
  metrics=['completed','high_alert_coverage','risk_weighted_coverage','risk_weighted_latency_min']
  rows=[]
  for r in analytics():
   if str(r.get('fleet')) not in list(map(str,fleets)) or str(r.get('horizon_min')) not in list(map(str,horizons)) or r.get('metric') not in metrics:continue
   scale=100 if 'coverage' in r['metric'] else 1
   rows.append({**{k:r.get(k) for k in ('fleet','horizon_min','policy','metric','n')},'mean':round(float(r['mean'])*scale,3),'ci95':[round(float(r[k])*scale,3) for k in ('mean_ci95_low','mean_ci95_high')]})
  evidence['F3_04']={'rows':rows,'coverage_unit':'percent','latency_unit':'minutes','limitations':'Fixed scenarios; queue/tie randomization; conditional mean confidence intervals, not field uncertainty; risk-weighted metrics are policy-aligned; latency includes all feasible missions, not only completed within horizon.'}
 if mode=='inspection':
  evidence['UPLOAD_ARCHIVE']={'recent_records':[{'evidence_id':r['evidence_id'],'mode':r['metadata'].get('mode'),'inference_status':r['inference_status'],'association_verified':False} for r in history()[:8]],'limitation':'No verified asset association; archive metadata alone cannot establish damage or ash causation.'}
 evidence['DOMAIN']={'scope':'Energy situational awareness here means synthetic energy infrastructure risk, mission feasibility and verification progress; not measured electricity output.','sim_min':'Observation clock, not flight duration or endurance.','endurance':'Modeled available flight duration constraint; exact threshold not supplied here.','F4_01':'Digital Twin snapshot evidence section, not asset ID.','flight_authorized_false':'This research system cannot authorize actual flights; not a statement about legal airspace permission.'}
 return evidence

@app.post('/api/v1/copilot')
def copilot(q:Question):
 import requests, logging, uuid
 if not 1<=len(q.question.strip())<=2000:raise HTTPException(422,'Question length 1–2000')
 if q.intent not in ('auto','summary','priority','analytics','inspection','limitations','weather','unavailable'):raise HTTPException(422,'Invalid intent')
 request_id=str(uuid.uuid4()); start=time.perf_counter(); logger=logging.getLogger('uvicorn.error')
 mode=resolve_intent(q)
 evidence=copilot_evidence(q)
 payload=json.dumps(evidence,ensure_ascii=False,separators=(',',':'),allow_nan=False)
 facts=computed(evidence,mode); opts=options(evidence,mode)
 prompt=('Select the ordering of all supplied explanation keys for the question. Return ONLY comma-separated keys, each exactly once. Do not write prose or calculate numbers. Evidence JSON: '+payload+' Allowed keys and meanings: '+json.dumps(opts))
 timeout=float(os.environ.get('ENERGY_LLM_TIMEOUT','300'))
 def elapsed():return round((time.perf_counter()-start)*1000,2)
 # The backend evidence is already computed; upstream failure must not erase it.
 fallback_reason=None; raw_answer=''; finish=None; usage={}; j={}; warnings=[]
 try:
  r=requests.post('http://127.0.0.1:1234/v1/chat/completions',json={'model':'meta-llama-3.1-8b-instruct','messages':[{'role':'system','content':prompt},{'role':'user','content':q.question}],'temperature':.1,'max_tokens':128,'stream':False},timeout=(5,timeout))
  r.raise_for_status();j=r.json();choice=j['choices'][0];raw_answer=choice['message']['content']
  if not isinstance(raw_answer,str) or not raw_answer.strip():raise ValueError('Empty or invalid model response')
  finish=choice.get('finish_reason');usage=j.get('usage') or {}
  if not isinstance(usage,dict):usage={}
 except requests.Timeout:fallback_reason='LLM_TIMEOUT'
 except requests.ConnectionError:fallback_reason='LLM_CONNECTION'
 except requests.HTTPError:fallback_reason='LLM_HTTP_ERROR'
 except (ValueError,KeyError,IndexError,TypeError,AttributeError):fallback_reason='LLM_INVALID_RESPONSE'
 except requests.RequestException:fallback_reason='LLM_REQUEST_ERROR'
 if fallback_reason:
  raw_answer='';finish=None;usage={};j={}
 answer,accepted=interpret(raw_answer,finish,opts,facts['source'])
 if not accepted and not fallback_reason:fallback_reason='LLM_NONSTOP_FINISH' if finish!='stop' else 'LLM_INVALID_SELECTION'
 if fallback_reason:warnings.append('Deterministic explanation used: '+fallback_reason)
 if not usage.get('completion_tokens'):warnings.append('Completion token count missing or zero; token metrics unavailable.')
 result={'copilot_version':'0.3.4.8','resolved_intent':mode,'validation_scope':'Strict allowlisted explanation ordering; numerical tables are deterministic, not LLM output. No free-form factual validation claimed.','question':q.question,'intent':q.intent,'sim_min':q.sim_min,'answer':answer,'raw_model_answer':raw_answer,'llm_selection_accepted':accepted,'explanation_origin':'llm_ordered_templates' if accepted else 'deterministic_fallback','fallback_reason':fallback_reason,'computed':facts,'model':j.get('model'),'evidence':evidence,'usage':usage,'elapsed_ms':elapsed(),'request_id':request_id,'finish_reason':finish,'context_chars':len(payload),'warnings':warnings,'review_required':True,'flight_authorized':False}
 # Local evaluation ledger: no raw prompts/media/model output persisted automatically.
 record={k:result[k] for k in ('copilot_version','request_id','intent','resolved_intent','sim_min','elapsed_ms','finish_reason','explanation_origin','fallback_reason','model','llm_selection_accepted','context_chars')}
 record.update({'utc':datetime.now(timezone.utc).isoformat(),'source':facts['source'],'question_sha256':hashlib.sha256(q.question.encode('utf-8')).hexdigest()})
 try:
  with LOCK:
   with (RUNTIME/'copilot_evaluation_v0348.jsonl').open('a',encoding='utf-8') as log:log.write(json.dumps(record,ensure_ascii=False)+'\n')
 except OSError:
  warnings.append('Evaluation ledger write failed; download the response JSON for diagnostics.')
 logger.info('Copilot result %s',json.dumps(record))
 return result

app.mount('/',StaticFiles(directory=Path(__file__).parent/'mobile_web',html=True),name='web')

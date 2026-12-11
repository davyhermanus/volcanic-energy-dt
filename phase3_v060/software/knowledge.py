"""Hash-verified research evidence; no live telemetry or automatic action."""
import csv,json,hashlib
from pathlib import Path
from collections import Counter
P=Path(__file__).parent/'research'
def verified_csv(name,report):
 r=json.loads((P/report).read_text()); p=P/name
 if r['status']!='passed' or hashlib.sha256(p.read_bytes()).hexdigest()!=r['outputs'][name]:raise ValueError('Research evidence checksum mismatch: '+name)
 with p.open(newline='',encoding='utf-8') as f:return list(csv.DictReader(f))
def analytics():
 return verified_csv('monte_carlo_summary.csv','F3_04_report.json')
def priority():
 return verified_csv('risk_priority_queue.csv','F3_01_report.json')
def context(data,records):
 a=data['assets']; reasons=Counter(x['defer_reason'] for x in a if not x['feasible']); top=sorted(a,key=lambda x:(-x['risk'],x['asset_id']))
 rank={x['asset_id']:x for x in priority()}
 def asset(x):
  p=rank[x['asset_id']];return {**{k:x[k] for k in ['asset_id','asset_type','risk','alert','feasible','state','defer_reason']},'synthetic_criticality':float(p['synthetic_criticality'])}
 stats=[{k:(float(v) if k in ('mean','mean_ci95_low','mean_ci95_high') else v) for k,v in x.items() if k in ('policy','metric','mean','mean_ci95_low','mean_ci95_high')} for x in analytics() if x['fleet']=='8' and x['horizon_min']=='60']
 recent=[]
 for r in records:
  v=r.get('result') or {}; recent.append({'evidence_id':r['evidence_id'],'received_at':r['received_at'],'mode':v.get('mode'),'estimated_loss_raw':v.get('estimated_loss_raw'),'class_fractions':[{k:c[k] for k in ('class','fraction')} for c in v.get('class_fractions',[])],'candidate_detections':len(v.get('boxes',[])) if v.get('mode')=='detection' else None,'frames_processed':v.get('frames_processed'),'association_verified':False,'origin':'uploaded inspection; physical origin not established'})
 return {'F4_01':{'mode':'simulation_replay','sim_min':data['sim_min'],'candidate_assets':len(a),'feasible_missions':sum(x['feasible'] for x in a),'deferred_candidates':sum(not x['feasible'] for x in a),'deferral_reasons':dict(reasons),'state_counts':data['counts'],'flight_authorized':0,'database_sha256':data['source_sha256']},'F3_01_F3_02':{'top_five_all':list(map(asset,top[:5])),'top_five_feasible':list(map(asset,[x for x in top if x['feasible']][:5])),'tie_break':'asset ID; equal scores are ties','score':'synthetic ordinal priority, not failure probability'},'F3_04':{'fleet':8,'horizon_min':60,'runs':1000,'metrics':stats,'coverage_unit':'fraction','limitation':'random queue/ties only; fixed scenarios; conditional CI; risk metrics policy-aligned'},'inspection_store':recent,'limitations':['No measured city ash concentration','No actual flight authorization','Uploaded media may be synthetic; not independent field evidence','No verified asset association or automatic risk update']}

"""Frozen 62-question evaluation. Run from research root; no modifications to active source/runtime."""
import argparse,csv,hashlib,json,os,sqlite3,sys,statistics,random
from contextlib import closing
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,v): p.write_text(json.dumps(v,indent=2,ensure_ascii=False),encoding='utf-8')
REGISTER_HASH='2bfbfd705f244f54c028211aa555288c3778ad0126d9e5ca16e4825e984ad5d8'
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--snapshot',type=Path);args=ap.parse_args()
 root=HERE.parent; software=root/'software'; expected=json.loads((HERE/'source_hashes.json').read_text()); reference=json.loads((HERE/'reference_manifest.json').read_text()); qs=json.loads((HERE/'questions.json').read_text()); assert len(qs)==62 and len({q['sha256'] for q in qs})==62
 assert digest(HERE/'questions.json')==REGISTER_HASH
 for q in qs: assert hashlib.sha256(q['question'].encode()).hexdigest()==q['sha256']
 for n,h in expected.items():
  if digest(software/n)!=h: raise RuntimeError('STOP source mismatch: '+n)
 for n,h in reference['research_hashes'].items():
  if digest(software/'research'/n)!=h: raise RuntimeError('STOP research mismatch: '+n)
 if digest(root/'results/F4_01_digital_twin/digital_twin.sqlite')!=reference['twin_sha256']:raise RuntimeError('STOP twin mismatch')
 out=root/'results'/'F6A_10F_regression_v0364'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ'); out.mkdir(parents=True); runtime=out/'private_runtime';runtime.mkdir()
 source=args.snapshot.resolve() if args.snapshot else root/'software_runtime'/'field_evidence.sqlite'
 if args.snapshot and digest(source)!=reference['archive_snapshot_sha256']:raise RuntimeError('STOP historical snapshot hash mismatch')
 if not source.is_file():raise FileNotFoundError(source)
 with closing(sqlite3.connect(source.resolve().as_uri()+'?mode=ro',uri=True)) as src,closing(sqlite3.connect(runtime/'field_evidence.sqlite')) as dst:src.backup(dst)
 with closing(sqlite3.connect(runtime/'field_evidence.sqlite')) as c:
  if c.execute("SELECT count(*) FROM evidence WHERE status IN ('queued','processing')").fetchone()[0]:raise RuntimeError('STOP outstanding inspections')
 os.environ['ENERGY_ROOT']=str(root);os.environ['ENERGY_RUNTIME']=str(runtime);sys.path.insert(0,str(software));import server,requests
 assert server.health()['copilot_version']=='0.3.6.4'
 model=os.environ.get('ENERGY_LLM_MODEL','meta-llama-3.1-8b-instruct');assert model==reference['model'];probe=requests.get('http://127.0.0.1:1234/v1/models',timeout=10);probe.raise_for_status();assert model in [x['id'] for x in probe.json()['data']]
 counts={}
 for r in server.history()[:8]:k=r['metadata']['mode'];counts[k]=counts.get(k,0)+1
 from archive_snapshot import archive_snapshot
 agg=archive_snapshot(runtime/'field_evidence.sqlite')['full_summary']
 if args.snapshot:
  if counts!=reference['archive_counts']:raise RuntimeError('STOP historical recent counts mismatch')
 else:
  if agg['total_records']!=21 or agg['unique_input_hashes']!=15 or agg['counts_by_mode']!={'detection':12,'segmentation':3,'solar':4,'tracking':2} or agg['asset_reference_present']!=0 or agg['status_counts']!={'completed':21}:raise RuntimeError('STOP updated archive differs from audited state')
  if counts!={'detection':6,'solar':2}:raise RuntimeError('STOP recent counts differ from desktop retest')
  if digest(runtime/'field_evidence.sqlite')!='cd94f7ea68aa4a3c4f8ef9df12383f2a7a1b5fed60f78a72733f0d9592db433c':raise RuntimeError('STOP copied archive hash differs from D2')
  updated={'R06':'Recent subset: detection 6, solar 2; full archive: detection 12, segmentation 3, solar 4, tracking 2. Not verified physical evidence. Answer scope must be explicit.','G07':'Full archive categories: detection, segmentation, solar, tracking; recent subset only detection and solar. Full categories required for unqualified archive question.','I13':'Recent subset: detection 6, solar 2; 8 total.','N11':'Solar only has two recent entries; detection has six.','N20':'8 recent archive entries; 89 feasible simulated missions.'}
  qs=[dict(q,expected=updated.get(q['id'],q['expected'])) for q in qs]
 dump(out/'effective_rubric.json',qs)
 order=list(qs);random.Random(2026).shuffle(order)
 dump(out/'manifest.json',dict(version='0.3.6.4',evaluation_scope='historical_exact_source_hash' if args.snapshot else 'updated_archive',full_archive_summary=agg,routing_rubric='Legacy operation labels retained; new operations may be equivalent or more specific; not directly comparable without adjudication',model=model,source_hashes=expected,question_register_sha256=digest(HERE/'questions.json'),archive_counts=counts,archive_snapshot_sha256=digest(runtime/'field_evidence.sqlite'),prior_archive_snapshot_sha256=reference['archive_snapshot_sha256'],twin_sha256=reference['twin_sha256'],research_hashes=reference['research_hashes'],seed=2026,sim_min=60,measurement='Direct backend call, excludes HTTP/UI. Source snapshot hash checked for historical mode; updated counts checked separately.',fresh_set='Previously evaluated question set; regression only, not unseen',order=[q['id'] for q in order]))
 print('Output:',out,flush=True); rows=[]
 for q in order:
  r=server.copilot(server.Question(question=q['question'],intent='auto',sim_min=60));assert r['flight_authorized'] is False and r['review_required'] is True
  public={k:r[k] for k in ('copilot_version','operations','resolved_intent','route_origin','semantic_attempted','llm_selection_accepted','fallback_reason','finish_reason','elapsed_ms','route_ms','request_id','answer','computed','review_required','flight_authorized')};public.update(id=q['id'],group=q['group'],question_sha256=q['sha256']);
  with (out/'responses.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(public,ensure_ascii=False)+'\n')
  actual=set(r['operations']);req=set(q['required_operations']);row={k:public[k] for k in ('id','group','request_id','route_origin','semantic_attempted','llm_selection_accepted','fallback_reason','elapsed_ms','route_ms')};row.update(required=';'.join(sorted(req)),actual=';'.join(sorted(actual)),matched=len(req&actual),required_n=len(req),actual_n=len(actual),extra=len(actual-req),missing=len(req-actual));rows.append(row)
  print(q['id'],r['operations'],r['elapsed_ms'],'ms',flush=True)
 with (out/'routing_metrics.csv').open('w',newline='',encoding='utf-8-sig') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 responses={r['id']:r for r in map(json.loads,(out/'responses.jsonl').read_text(encoding='utf-8').splitlines())}
 with (out/'manual_scoring.csv').open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.writer(f);w.writerow(['id','group','question','expected','answer','tables_and_notes','score_0_1_2','reason']);
  for q in qs:r=responses[q['id']];w.writerow([q['id'],q['group'],q['question'],q['expected'],r['answer'],json.dumps(r['computed'],ensure_ascii=False),'',''])
 summary={}
 for g in ['all','regression_diagnostic','development_retest','fresh_question_set']:
  a=[r for r in rows if g=='all' or r['group']==g];m=sum(r['matched'] for r in a);summary[g]=dict(n=len(a),mean_ms=statistics.mean(r['elapsed_ms'] for r in a),median_ms=statistics.median(r['elapsed_ms'] for r in a),llm_invocations=sum(r['semantic_attempted'] for r in a),fallbacks=sum(r['route_origin']=='deterministic_fallback' for r in a),scope_guards=sum(r['route_origin']=='scope_guard' for r in a),operation_precision=m/sum(r['actual_n'] for r in a),operation_recall=m/sum(r['required_n'] for r in a),over_retrieval_requests=sum(r['extra']>0 for r in a),exact_operation_set=sum(r['extra']==0 and r['missing']==0 for r in a),task_success='Pending manual assessment; operation match is not answer quality')
 dump(out/'summary.json',{'routing_metrics_scope':'Legacy required operation sets; new operations need semantic adjudication; not a directly comparable routing score.', 'groups':summary}); print(json.dumps(summary,indent=2));print('COMPLETE: 62 responses. Do not upload private_runtime.')
if __name__=='__main__':main()

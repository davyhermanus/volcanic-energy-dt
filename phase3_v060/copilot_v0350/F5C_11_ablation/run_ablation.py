"""Paired routing ablation, v0.3.5.0. Run from research root with active environment."""
import csv, hashlib, json, os, random, sqlite3, sys, time, statistics
from pathlib import Path
from datetime import datetime, timezone
from contextlib import closing
from unittest.mock import patch
HERE=Path(__file__).resolve().parent

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def no_llm(router, question, explicit='auto'):
    start=time.perf_counter(); g=router.guard(question)
    mode=g or (explicit if explicit!='auto' else router.fallback(question))
    return dict(mode=mode,route_origin='scope_guard' if g else 'explicit_mode' if explicit!='auto' else 'deterministic_only',semantic_attempted=False,semantic_accepted=False,fallback_reason=None,raw='',finish=None,usage={},model=None,route_ms=round((time.perf_counter()-start)*1000,2))

def main():
    root=HERE.parent; software=root/'software'
    expected={'server.py':'2c0a68a8d3f799612659ec4bf56ac8a14b9173567e2bf323e0efe189cf996797','hybrid.py':'19ec919e428786e512f321f776ebddb66c7d981fa4c1c79e42e096c7fdf070df','semantic_router.py':'e70e8e0e98330381ab3af505fab33d5e87ab7026d11d4870e293e888fcd0d0b1'}
    for name,h in expected.items():
        if digest(software/name)!=h: raise RuntimeError(f'Baseline checksum mismatch: {name}. Do not modify files; report this error.')
    questions=json.loads((HERE/'questions.json').read_text()); assert len(questions)==20 and len({q['sha256'] for q in questions})==20
    assert all(hashlib.sha256(q['question'].encode()).hexdigest()==q['sha256'] for q in questions)
    # Isolate runtime: SQLite backup includes committed WAL data; original is opened read-only.
    source=root/'software_runtime'/'field_evidence.sqlite'
    if not source.is_file(): raise FileNotFoundError(source)
    out=root/'results'/'F5C_11_ablation'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ'); out.mkdir(parents=True)
    runtime=out/'private_runtime'; runtime.mkdir()
    with closing(sqlite3.connect(source.resolve().as_uri()+'?mode=ro',uri=True)) as src, closing(sqlite3.connect(runtime/'field_evidence.sqlite')) as dst: src.backup(dst)
    # Do not silently change archive state via server startup.
    with closing(sqlite3.connect(runtime/'field_evidence.sqlite')) as c:
        if c.execute("SELECT count(*) FROM evidence WHERE status IN ('queued','processing')").fetchone()[0]: raise RuntimeError('Wait for outstanding inspections before ablation.')
    os.environ['ENERGY_ROOT']=str(root); os.environ['ENERGY_RUNTIME']=str(runtime)
    sys.path.insert(0,str(software)); import server, semantic_router as router
    if server.health()['copilot_version']!='0.3.5.0': raise RuntimeError('Wrong version')
    import requests
    probe=requests.get('http://127.0.0.1:1234/v1/models',timeout=10); probe.raise_for_status()
    model=os.environ.get('ENERGY_LLM_MODEL','meta-llama-3.1-8b-instruct')
    if model not in [x['id'] for x in probe.json()['data']]: raise RuntimeError('Expected LM Studio model not listed: '+model)
    archive=server.history()[:8]; archive_counts={}
    for r in archive:
        k=r['metadata']['mode']; archive_counts[k]=archive_counts.get(k,0)+1
    if archive_counts!={'detection':2,'segmentation':2,'solar':1,'tracking':1}: raise RuntimeError(f'Archive differs from original question register: {archive_counts}')
    original=server.classify
    rows=[]; rng=random.Random(2026); order=['hybrid']*10+['deterministic_only']*10; rng.shuffle(order)
    manifest=dict(version='0.3.5.0',baseline_sha256=expected,question_register_sha256=digest(HERE/'questions.json'),model=model,sim_min=60,seed=2026,archive_counts=archive_counts,archive_snapshot_sha256=digest(runtime/'field_evidence.sqlite'),twin_sha256=digest(server.TWIN),research_hashes={p.name:digest(p) for p in (software/'research').glob('*') if p.is_file()},measurement='Direct endpoint invocation; backend latency; no HTTP/UI overhead',scope='same existing guard/fallback; only semantic invocation removed; not optimized rules baseline')
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print('Output:',out,flush=True)
    # No model call in deterministic arm. The actual endpoint and evidence engine are unchanged.
    for q,first in zip(questions,order):
        for arm in (first,'deterministic_only' if first=='hybrid' else 'hybrid'):
            with patch.object(server,'classify',original if arm=='hybrid' else lambda question,explicit='auto':no_llm(router,question,explicit)):
                if arm=='deterministic_only':
                    with patch.object(router.requests,'post',side_effect=AssertionError('Unexpected LLM call')): r=server.copilot(server.Question(question=q['question'],intent='auto',sim_min=60))
                else: r=server.copilot(server.Question(question=q['question'],intent='auto',sim_min=60))
            assert r['flight_authorized'] is False and r['review_required'] is True
            if arm=='deterministic_only': assert not r['semantic_attempted']
            # Exclude raw LLM text and private archive IDs from shareable response.
            public={k:r[k] for k in ('copilot_version','resolved_intent','route_origin','semantic_attempted','llm_selection_accepted','fallback_reason','finish_reason','elapsed_ms','route_ms','request_id','answer','computed','review_required','flight_authorized')}
            public.update(id=q['id'],arm=arm,question_sha256=q['sha256'])
            with (out/'responses.jsonl').open('a',encoding='utf-8') as f: f.write(json.dumps(public,ensure_ascii=False)+'\n')
            rows.append({k:public[k] for k in ('id','arm','resolved_intent','route_origin','semantic_attempted','llm_selection_accepted','fallback_reason','finish_reason','elapsed_ms','route_ms','request_id','question_sha256')})
            print(q['id'],arm,r['resolved_intent'],r['elapsed_ms'],'ms',flush=True)
    with (out/'routing_metrics.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    # Blind response scoring: labels shuffled; key stored separately.
    shuffled=list(range(len(rows)));rng.shuffle(shuffled); responses=[json.loads(l) for l in (out/'responses.jsonl').read_text(encoding='utf-8').splitlines()]; key=[]
    with (out/'manual_scoring.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(['blind_id','question_id','question','expected','answer','tables_and_notes','score_0_1_2','reason'])
        for i,j in enumerate(shuffled,1):
            r=responses[j]; q=next(q for q in questions if q['id']==r['id']); b=f'B{i:02}';key.append(dict(blind_id=b,id=r['id'],arm=r['arm']))
            w.writerow([b,r['id'],q['question'],q['expected'],r['answer'],json.dumps(r['computed'],ensure_ascii=False),'',''])
    (out/'blinding_key.json').write_text(json.dumps(key,indent=2))
    stats={}
    for arm in ('hybrid','deterministic_only'):
        a=[r for r in rows if r['arm']==arm];stats[arm]=dict(n=len(a),mean_ms=statistics.mean(r['elapsed_ms'] for r in a),median_ms=statistics.median(r['elapsed_ms'] for r in a),llm_invocations=sum(r['semantic_attempted'] for r in a),fallbacks=sum(r['route_origin']=='deterministic_fallback' for r in a),scope_guards=sum(r['route_origin']=='scope_guard' for r in a))
    (out/'summary.json').write_text(json.dumps(stats,indent=2));print(json.dumps(stats,indent=2));print('COMPLETE: 40 responses. Do not upload private_runtime.')
if __name__=='__main__':main()

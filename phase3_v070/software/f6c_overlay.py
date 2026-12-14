"""Read-only current synthetic association overlay; not physical evidence or mission state."""
from contextlib import closing
from datetime import datetime, timezone
from collections import Counter
from fastapi import APIRouter

def inventory(twin):
    with closing(twin()) as c:
        return [dict(r) for r in c.execute('SELECT asset_id,scenario_id,asset_type,x_km,y_km FROM asset ORDER BY asset_id')]

def snapshot(db,twin,twin_digest):
    assets=inventory(twin)
    canonical={a['asset_id']:a for a in assets}
    with closing(db()) as c:
        c.execute('BEGIN')
        exists=bool(c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='f6c_review_events'").fetchone())
        events=0; rows=[]
        if exists:
            events=c.execute('SELECT COUNT(*) FROM f6c_review_events').fetchone()[0]
            rows=[dict(r) for r in c.execute('''SELECT r.event_id,r.evidence_id,r.asset_id,r.decision,r.scope,r.reviewed_at,r.evidence_digest,r.twin_digest,e.digest AS current_digest,e.status AS inference_status
            FROM f6c_review_events r JOIN (SELECT evidence_id,MAX(rowid) AS last_row FROM f6c_review_events GROUP BY evidence_id) x ON r.rowid=x.last_row
            LEFT JOIN evidence e ON e.id=r.evidence_id ORDER BY r.evidence_id''')]
    latest=[]
    for r in rows:
        a=canonical.get(r['asset_id'])
        valid=bool(a and r['scope']=='synthetic_demo' and r['twin_digest']==twin_digest and r['evidence_digest']==r['current_digest'] and r['inference_status']=='completed')
        latest.append({k:r[k] for k in ('event_id','evidence_id','asset_id','decision','scope','reviewed_at')} | {'scenario_id':a['scenario_id'] if a else None,'asset_type':a['asset_type'] if a else None,'binding_current':valid,'synthetic_association_accepted':bool(valid and r['decision']=='accepted')})
    active=[r for r in latest if r['synthetic_association_accepted']]
    counts=Counter(r['asset_id'] for r in active)
    return {'available':exists,'source':'F6C_REVIEW_LEDGER','scope':'synthetic_demo','as_of_utc':datetime.now(timezone.utc).isoformat(),'event_count':events,'reviewed_evidence_count':len(latest),'latest_decisions':dict(Counter(r['decision'] for r in latest)), 'active_association_count':len(active),'active_asset_count':len(counts),'active_by_asset':dict(counts),'latest':latest,'physical_association_verified':False,'flight_authorized':False,'mission_state_modified':False,'limitation':'Current human-reviewed synthetic associations, not as-of simulation time. No physical verification, measured asset condition, or mission/flight authorization.'}

def attach(twin_response,overlay):
    for a in twin_response['assets']:
        a['synthetic_review_count']=overlay['active_by_asset'].get(a['asset_id'],0)
    twin_response['review_overlay']={k:v for k,v in overlay.items() if k!='latest'}
    return twin_response

def create_overlay_router(db,twin,twin_digest):
    router=APIRouter(prefix='/api/v1/review-context')
    @router.get('/assets')
    def assets():
        return {'assets':inventory(twin),'scope':'synthetic_demo','source_sha256':twin_digest,'flight_authorized':False}
    @router.get('/overlay')
    def overlay():
        return snapshot(db,twin,twin_digest)
    return router

def review_answer(s):
    if not s['available']:
        return 'Review ledger is unavailable; no association status can be inferred.'
    d=s['latest_decisions']
    text=f"Review ledger: {s['event_count']} audit events across {s['reviewed_evidence_count']} reviewed evidence records. Latest decisions: accepted {d.get('accepted',0)}, revoked {d.get('revoked',0)}, rejected {d.get('rejected',0)}. Active synthetic associations: {s['active_association_count']} across {s['active_asset_count']} assets."
    active=[r for r in s['latest'] if r['synthetic_association_accepted']]
    if active:
        text+=' Active asset IDs: '+', '.join(sorted(s['active_by_asset']))+'.'
    if s['latest']:
        text+=' Latest review states (up to 10): '+ '; '.join(f"{r['asset_id']}: {r['decision']} (evidence {r['evidence_id']})" for r in s['latest'][:10])+'.'
    if d.get('accepted',0)!=s['active_association_count']:
        text+=' Some accepted decisions have an invalid or stale binding and are excluded from active associations.'
    return text+' Associations are synthetic demonstrations only, not verified physical asset conditions. Review state is current, not simulation-time historical state; simulated mission counts and risk scores are unchanged. No flight authorization.'

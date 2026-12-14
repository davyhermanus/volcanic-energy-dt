"""Human-supervised synthetic association ledger API; no flight authority."""
import os, secrets, sqlite3, uuid
from contextlib import closing
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Header, Depends
from pydantic import BaseModel, Field
from typing import Literal

class Review(BaseModel):
    asset_id: str = Field(min_length=1,max_length=100)
    decision: Literal['accepted','rejected','revoked']
    reviewer: str = Field(min_length=1,max_length=120)
    reason: str = Field(min_length=1,max_length=2000)
    expected_event_id: str | None = None
    scope: Literal['synthetic_demo']

def create_router(db,twin,twin_digest):
    router=APIRouter(prefix='/api/v1/reviews')
    def authorize(x_review_token: str = Header(default='')):
        token=os.environ.get('ENERGY_REVIEW_TOKEN','')
        if not token: raise HTTPException(503,'Review API disabled without ENERGY_REVIEW_TOKEN')
        if not secrets.compare_digest(x_review_token.encode(),token.encode()): raise HTTPException(401,'Reviewer authentication required')
    def ready(c):
        if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='f6c_review_events'").fetchone():
            raise HTTPException(503,'Run F6C.02 migration first')
    def latest(c,id):
        return c.execute('SELECT * FROM f6c_review_events WHERE evidence_id=? ORDER BY rowid DESC LIMIT 1',(id,)).fetchone()
    def status(c,id):
        r=latest(c,id)
        return {'evidence_id':id,'latest_event':dict(r) if r else None,'synthetic_association_accepted':bool(r and r['decision']=='accepted'),'physical_association_verified':False,'flight_authorized':False}
    @router.get('/{id}',dependencies=[Depends(authorize)])
    def history(id:str):
        with closing(db()) as c:
            ready(c)
            if not c.execute('SELECT 1 FROM evidence WHERE id=?',(id,)).fetchone(): raise HTTPException(404,'Unknown evidence')
            return {**status(c,id),'events':[dict(r) for r in c.execute('SELECT * FROM f6c_review_events WHERE evidence_id=? ORDER BY rowid',(id,))]}
    @router.post('/{id}',dependencies=[Depends(authorize)],status_code=201)
    def review(id:str,q:Review):
        if not q.reviewer.strip() or not q.reason.strip(): raise HTTPException(422,'Reviewer and reason required')
        with closing(twin()) as t:
            if not t.execute('SELECT 1 FROM asset WHERE asset_id=?',(q.asset_id,)).fetchone(): raise HTTPException(404,'Unknown synthetic asset')
        with closing(db()) as c,c:
            c.execute('PRAGMA foreign_keys=ON');c.execute('BEGIN IMMEDIATE');ready(c)
            e=c.execute('SELECT status,digest FROM evidence WHERE id=?',(id,)).fetchone()
            if not e: raise HTTPException(404,'Unknown evidence')
            if e['status']!='completed': raise HTTPException(409,'Evidence processing not completed')
            last=latest(c,id)
            if q.expected_event_id!=(last['event_id'] if last else None): raise HTTPException(409,'Review changed; reload history')
            if last and last['decision']=='accepted':
                if q.decision!='revoked' or q.asset_id!=last['asset_id']: raise HTTPException(409,'Revoke existing association first')
            elif q.decision=='revoked': raise HTTPException(409,'No accepted association to revoke')
            event=(str(uuid.uuid4()),id,q.asset_id,q.decision,q.scope,q.reviewer.strip(),q.reason.strip(),datetime.now(timezone.utc).isoformat(),e['digest'],twin_digest)
            c.execute('INSERT INTO f6c_review_events(event_id,evidence_id,asset_id,decision,scope,reviewer,reason,reviewed_at,evidence_digest,twin_digest) VALUES(?,?,?,?,?,?,?,?,?,?)',event)
            return status(c,id)
    return router

import unittest, tempfile, sqlite3, os
from pathlib import Path
from contextlib import closing
from unittest.mock import patch
from fastapi import FastAPI
from fastapi.testclient import TestClient
from f6c_prepare import DDL, TRIGGERS
from f6c_review import create_router

class ReviewTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
  self.dbpath=Path(self.tmp.name)/'db.sqlite'; self.tpath=Path(self.tmp.name)/'twin.sqlite'
  with closing(self.db()) as c,c:
   c.execute('CREATE TABLE evidence(id TEXT PRIMARY KEY,status TEXT,digest TEXT)');c.executemany('INSERT INTO evidence VALUES(?,?,?)',[('e1','completed','digest1'),('e2','queued','digest2')]);c.execute(DDL)
   for sql in TRIGGERS:c.execute(sql)
  with closing(sqlite3.connect(self.tpath)) as c,c:c.execute('CREATE TABLE asset(asset_id TEXT PRIMARY KEY)');c.execute("INSERT INTO asset VALUES('a1')")
  self.original=self.tpath.read_bytes(); self.env=patch.dict(os.environ,{'ENERGY_REVIEW_TOKEN':'test-only'}); self.env.start();self.addCleanup(self.env.stop)
  app=FastAPI();app.include_router(create_router(self.db,self.twin,'twinhash'));self.client=TestClient(app);self.headers={'X-Review-Token':'test-only'}; self.url='/api/v1/reviews/e1'
  self.body=dict(asset_id='a1',decision='accepted',reviewer='reviewer demo',reason='Synthetic demonstration only',scope='synthetic_demo')
 def db(self):
  c=sqlite3.connect(self.dbpath);c.row_factory=sqlite3.Row;return c
 def twin(self):
  c=sqlite3.connect(self.tpath.as_uri()+'?mode=ro',uri=True);c.row_factory=sqlite3.Row;return c
 def post(self,**kw):return self.client.post(self.url,headers=self.headers,json={**self.body,**kw})
 def test_auth(self):
  self.assertEqual(self.client.post(self.url,json=self.body).status_code,401)
  self.assertEqual(self.client.get(self.url,headers={'X-Review-Token':'bad'}).status_code,401)
  with patch.dict(os.environ,{'ENERGY_REVIEW_TOKEN':''}):self.assertEqual(self.client.get(self.url,headers=self.headers).status_code,503)
 def test_initial(self):
  r=self.client.get(self.url,headers=self.headers).json();self.assertEqual(r['events'],[]);self.assertFalse(r['synthetic_association_accepted'])
 def test_accept_revoke(self):
  r=self.post();self.assertEqual(r.status_code,201);j=r.json();self.assertTrue(j['synthetic_association_accepted']);self.assertFalse(j['physical_association_verified']);self.assertFalse(j['flight_authorized']);eid=j['latest_event']['event_id'];self.assertEqual(self.post().status_code,409);self.assertEqual(self.post(expected_event_id=eid).status_code,409)
  r=self.post(decision='revoked',expected_event_id=eid);self.assertEqual(r.status_code,201);self.assertFalse(r.json()['synthetic_association_accepted']);self.assertEqual(len(self.client.get(self.url,headers=self.headers).json()['events']),2)
  with closing(self.db()) as c:self.assertEqual(tuple(c.execute("SELECT * FROM evidence WHERE id='e1'").fetchone()),('e1','completed','digest1'))
  self.assertEqual(self.tpath.read_bytes(),self.original)
 def test_reject(self):
  r=self.post(decision='rejected');self.assertEqual(r.status_code,201);self.assertFalse(r.json()['synthetic_association_accepted'])
 def test_invalid(self):
  self.assertEqual(self.post(asset_id='unknown').status_code,404);self.assertEqual(self.post(scope='physical').status_code,422);self.assertEqual(self.post(reason=' ').status_code,422);self.assertEqual(self.post(decision='revoked').status_code,409);self.assertEqual(self.client.post('/api/v1/reviews/e2',headers=self.headers,json=self.body).status_code,409);self.assertEqual(self.client.post('/api/v1/reviews/unknown',headers=self.headers,json=self.body).status_code,404)
 def test_append_only(self):
  self.post()
  with closing(self.db()) as c:
   for sql in ('DELETE FROM f6c_review_events',"UPDATE f6c_review_events SET reason='changed'"):
    with self.assertRaises(sqlite3.DatabaseError):c.execute(sql)
if __name__=='__main__':unittest.main()

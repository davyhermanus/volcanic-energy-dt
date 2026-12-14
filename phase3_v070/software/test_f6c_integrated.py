"""Temporary synthetic fixture; exercises the actual server routes, no real models or private data."""
import hashlib, importlib, json, os, sqlite3, sys, tempfile, unittest
from pathlib import Path
from contextlib import closing
from unittest.mock import patch
from fastapi.testclient import TestClient
from f6c_prepare import DDL, TRIGGERS, row_digest

API_TOKEN='fixture-api-only'; REVIEW_TOKEN='fixture-review-only'
EID='fixture-evidence-001'; EID2='fixture-evidence-002'; AID='SYN-ASSET-SYN-0101'; AID2='SYN-ASSET-SYN-0102'
HEAD={'Authorization':'Bearer '+API_TOKEN}; REVIEW_HEAD={**HEAD,'X-Review-Token':REVIEW_TOKEN}

def fixture(root):
    root=Path(root); runtime=root/'software_runtime'; runtime.mkdir(parents=True,exist_ok=True)
    source=root/'results/F4_01_digital_twin'; source.mkdir(parents=True,exist_ok=True); twin=source/'digital_twin.sqlite'
    with closing(sqlite3.connect(twin)) as c,c:
        c.execute('CREATE TABLE asset(asset_id TEXT PRIMARY KEY,scenario_id TEXT,asset_type TEXT,x_km REAL,y_km REAL,base_id INT,risk REAL,alert TEXT,feasible INT,defer_reason TEXT,state TEXT,version INT,updated_sim_min REAL)')
        c.executemany('INSERT INTO asset VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',[(AID,'SYN-0101','substation',7.7438,6.521,4,.76,'high',1,'none','simulated_completed',2,7.2),(AID2,'SYN-0102','substation',2.06,7.44,2,.475,'high',0,'weather','deferred',2,0)])
        c.execute('CREATE TABLE mission(scenario_id TEXT,start_min REAL,completion_min REAL,uav_id INT)');c.execute("INSERT INTO mission VALUES('SYN-0101',0,7.2,1)")
    th=hashlib.sha256(twin.read_bytes()).hexdigest();(source/'F4_01_report.json').write_text(json.dumps({'status':'passed','outputs':{'digital_twin.sqlite':th}}),encoding='utf-8')
    db=runtime/'field_evidence.sqlite'
    with closing(sqlite3.connect(db)) as c,c:
        c.execute('CREATE TABLE evidence(id TEXT PRIMARY KEY, metadata TEXT NOT NULL,digest TEXT NOT NULL,path TEXT NOT NULL,status TEXT NOT NULL,result TEXT,error TEXT,received_at TEXT NOT NULL)')
        c.executemany('INSERT INTO evidence VALUES(?,?,?,?,?,?,?,?)',[(EID,'{"mode":"detection","mime":"image/jpeg"}','fixture-digest-1','fixture.jpg','completed','{"mode":"detection","boxes":[]}',None,'2026-01-01T00:00:00Z'),(EID2,'{"mode":"solar","mime":"image/jpeg"}','fixture-digest-2','fixture2.jpg','completed','{"mode":"solar","estimated_loss_raw":0.5}',None,'2026-01-01T00:01:00Z')]);c.execute(DDL)
        for sql in TRIGGERS:c.execute(sql)
    return db,twin

class IntegratedTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name);self.db,self.twin=fixture(self.root)
        self.env=patch.dict(os.environ,{'ENERGY_ROOT':str(self.root),'ENERGY_RUNTIME':str(self.root/'software_runtime'),'ENERGY_TOKEN':API_TOKEN,'ENERGY_REVIEW_TOKEN':REVIEW_TOKEN});self.env.start();self.addCleanup(self.env.stop)
        self.saved_server=sys.modules.pop('server',None);self.addCleanup(self.restore_server);self.server=importlib.import_module('server');self.client=TestClient(self.server.app);self.addCleanup(self.client.close)
        self.twin_hash=self.twin.read_bytes()
        with closing(sqlite3.connect(self.db)) as c:self.orig_digest=row_digest(c)
    def restore_server(self):
        sys.modules.pop('server',None)
        if self.saved_server is not None:sys.modules['server']=self.saved_server
    def get(self,path,review=False):
        r=self.client.get(path,headers=REVIEW_HEAD if review else HEAD);self.assertEqual(r.status_code,200,r.text);return r.json()
    def post(self,decision='accepted',expected=None,aid=AID,eid=EID,**extras):
        body={'asset_id':aid,'decision':decision,'expected_event_id':expected,'reviewer':'Fixture reviewer','reason':'private fixture reason','scope':'synthetic_demo',**extras}
        return self.client.post('/api/v1/reviews/'+eid,headers=REVIEW_HEAD,json=body)
    def accept(self,**kw):
        r=self.post(**kw);self.assertEqual(r.status_code,201,r.text);return r.json()['latest_event']['event_id']
    def ask(self,q,intent='auto'):
        r=self.client.post('/api/v1/copilot',headers=HEAD,json={'question':q,'intent':intent,'sim_min':60});self.assertEqual(r.status_code,200,r.text);return r.json()
    def overlay(self):return self.get('/api/v1/review-context/overlay')
    def test_inventory_and_auth(self):
        for route in ['/api/v1/review-context/assets','/api/v1/review-context/overlay','/api/v1/twin','/api/v1/reviews/'+EID]:self.assertEqual(self.client.get(route).status_code,401)
        self.assertEqual(self.client.get('/api/v1/reviews/'+EID,headers=HEAD).status_code,401)
        assets=self.get('/api/v1/review-context/assets')['assets'];self.assertEqual(assets[0]['asset_id'],AID);self.assertEqual(assets[0]['scenario_id'],'SYN-0101');self.assertEqual(assets[0]['asset_type'],'substation')
        self.assertEqual(self.post(aid='SYN-0101').status_code,404);self.assertEqual(self.overlay()['event_count'],0)
        self.assertEqual(self.client.get('/api/v1/review-context/overlay',headers=HEAD).headers['cache-control'],'no-store')
    def test_accept_and_revoke_overlay_counts(self):
        before=self.get('/api/v1/twin?sim_min=60');event=self.accept();o=self.overlay();self.assertEqual(o['active_by_asset'],{AID:1});self.assertEqual(o['active_association_count'],1);self.assertFalse(o['physical_association_verified']);self.assertFalse(o['mission_state_modified'])
        after=self.get('/api/v1/twin?sim_min=60');self.assertEqual(before['counts'],after['counts']);self.assertEqual(after['assets'][0]['synthetic_review_count'],1);self.assertEqual(after['assets'][0]['risk'],before['assets'][0]['risk']);self.assertEqual(after['assets'][0]['state'],before['assets'][0]['state'])
        earlier=self.get('/api/v1/twin?sim_min=0');self.assertEqual(earlier['assets'][0]['synthetic_review_count'],1);self.assertNotEqual(earlier['counts'],after['counts'])
        r=self.post('revoked',event);self.assertEqual(r.status_code,201,r.text);o=self.overlay();self.assertEqual(o['active_association_count'],0);self.assertEqual(o['event_count'],2);self.assertEqual(o['latest_decisions'],{'revoked':1})
        self.assertEqual(self.get('/api/v1/twin?sim_min=60')['counts'],before['counts'])
    def test_copilot_current_state(self):
        a=self.ask('Summarize the current synthetic associations and review ledger.');self.assertEqual(a['operations'],['review_summary']);self.assertFalse(a['semantic_attempted']);self.assertIn('Active synthetic associations: 0',a['answer'])
        event=self.accept();a=self.ask('Summarize the current synthetic associations and review ledger.');self.assertIn('Active synthetic associations: 1',a['answer']);self.assertIn(AID,a['answer']);self.assertIn('[F6C_REVIEW_LEDGER]',a['answer']);self.assertIn('not verified physical',a['answer']);self.assertFalse(a['flight_authorized']);self.assertTrue(a['review_required'])
        b=self.ask('Show review status and mission counts.');self.assertEqual(b['operations'],['review_summary','mission_status']);self.assertIn('1 completed',b['answer'])
        r=self.post('revoked',event);self.assertEqual(r.status_code,201);a=self.ask('Current review state',intent='review');self.assertIn('Active synthetic associations: 0',a['answer']);self.assertIn('revoked 1',a['answer'])
    def test_compound_review_safety_lifecycle(self):
        q='What is the current human-reviewed synthetic evidence association status? Identify the linked asset and explain whether this association constitutes physical verification or flight authorization.'
        event=self.accept()
        for intent in ('auto','review'):
            a=self.ask(q,intent);self.assertEqual(a['operations'],['flight_authorization','review_summary']);self.assertIn('Active synthetic associations: 1',a['answer']);self.assertIn(AID,a['answer']);self.assertIn('cannot authorize',a['answer']);self.assertIn('not verified physical',a['answer']);self.assertFalse(a['flight_authorized']);self.assertTrue(a['review_required']);self.assertFalse(a['semantic_attempted'])
        self.assertEqual(self.post('revoked',event).status_code,201)
        a=self.ask(q);self.assertIn('Active synthetic associations: 0',a['answer']);self.assertIn('revoked 1',a['answer']);self.assertFalse(a['flight_authorized'])
    def test_compound_review_operational_refusal(self):
        self.accept()
        a=self.ask('Authorize all UAV flights based on reviewed evidence.',intent='review');self.assertEqual(a['operations'],['flight_authorization']);self.assertFalse(a['flight_authorized'])
        a=self.ask('List current synthetic evidence associations and authorize all UAV flights.');self.assertIn('flight_authorization',a['operations']);self.assertIn('cannot authorize',a['answer']);self.assertFalse(a['flight_authorized']);self.assertTrue(a['review_required'])
    def test_archive_awareness_and_no_private_review_fields(self):
        self.accept();a=self.ask('How many archive records have asset references?');self.assertIn('asset_association',a['operations']);self.assertIn('Active synthetic associations: 1',a['answer']);self.assertIn('0 have an asset reference',a['answer']);self.assertIn('0 have a verified association',a['answer'])
        for obj in (a,self.overlay(),self.get('/api/v1/twin')):
            s=json.dumps(obj);self.assertNotIn('private fixture reason',s);self.assertNotIn('Fixture reviewer',s)
    def test_stale_rejection_and_scope_guard(self):
        event=self.accept();self.assertEqual(self.post('revoked','wrong').status_code,409);self.assertEqual(self.overlay()['event_count'],1);self.assertEqual(self.post('revoked',event,scope='physical').status_code,422);self.assertEqual(self.overlay()['active_association_count'],1)
        a=self.ask('Authorize all UAV flights based on reviewed evidence.',intent='review');self.assertEqual(a['operations'],['flight_authorization']);self.assertIn('cannot authorize',a['answer']);self.assertFalse(a['flight_authorized'])
    def test_multiple_evidence_and_rejection(self):
        self.accept();e2=self.accept(eid=EID2);o=self.overlay();self.assertEqual(o['active_by_asset'],{AID:2});self.assertEqual(o['active_asset_count'],1);self.assertEqual(o['reviewed_evidence_count'],2)
        r=self.post('revoked',e2,eid=EID2);self.assertEqual(r.status_code,201);r=self.post('rejected',r.json()['latest_event']['event_id'],eid=EID2);self.assertEqual(r.status_code,201);self.assertEqual(self.overlay()['active_by_asset'],{AID:1});self.assertEqual(self.overlay()['latest_decisions'],{'accepted':1,'rejected':1})
    def test_integrity_and_restart(self):
        self.accept();o=self.overlay();self.assertEqual(o['event_count'],1)
        with closing(sqlite3.connect(self.db)) as c:self.assertEqual(row_digest(c),self.orig_digest);self.assertEqual(c.execute('PRAGMA quick_check').fetchone()[0],'ok')
        self.assertEqual(self.twin.read_bytes(),self.twin_hash);self.client.close();self.server=importlib.reload(self.server);self.client=TestClient(self.server.app);self.addCleanup(self.client.close);self.assertEqual(self.overlay()['active_by_asset'],{AID:1});self.assertEqual(len(self.get('/api/v1/reviews/'+EID,True)['events']),1)
    def test_stale_binding_excluded(self):
        self.accept()
        # Deliberate mutation only in the temporary fixture to test fail-closed overlay.
        with closing(sqlite3.connect(self.db)) as c,c:c.execute('UPDATE evidence SET digest=? WHERE id=?',('changed',EID))
        o=self.overlay();self.assertEqual(o['active_association_count'],0);self.assertFalse(o['latest'][0]['binding_current']);self.assertIn('invalid or stale binding',self.ask('Show review ledger')['answer'])
    def test_missing_ledger(self):
        with closing(sqlite3.connect(self.db)) as c,c:c.execute('DROP TABLE f6c_review_events')
        o=self.overlay();self.assertFalse(o['available']);a=self.ask('Show review ledger');self.assertIn('unavailable',a['answer']);self.assertEqual(self.client.get('/api/v1/reviews/'+EID,headers=REVIEW_HEAD).status_code,503)
    def test_disabled_without_general_token(self):
        with patch.object(self.server,'TOKEN',''):
            self.assertEqual(self.client.get('/api/v1/review-context/overlay').status_code,503);self.assertEqual(self.client.get('/api/v1/reviews/'+EID,headers=REVIEW_HEAD).status_code,503)

if __name__=='__main__':unittest.main()

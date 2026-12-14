import unittest,sqlite3,tempfile,json
from pathlib import Path
from contextlib import closing
from unittest.mock import Mock
from archive_snapshot import archive_snapshot
from query_planner import plan
from response_builder import build
from test_hybrid import TestHybrid

class TestArchive(unittest.TestCase):
 def test_archive_and_questions(self):
  with tempfile.TemporaryDirectory() as d:
   db=Path(d)/'test.sqlite'
   with closing(sqlite3.connect(db)) as c, c:
    c.execute('CREATE TABLE evidence(id TEXT,metadata TEXT,digest TEXT,status TEXT,result TEXT,received_at TEXT)')
    for mode,n in [('detection',12),('segmentation',3),('solar',4),('tracking',2)]:
     for i in range(n):
      key=f'{mode}-{i}';c.execute('INSERT INTO evidence VALUES(?,?,?,?,?,?)',(key,json.dumps({'mode':mode,'asset_ref':'','name':'PRIVATE'}),key,'completed',json.dumps({'estimated_loss_raw':0.3+i*.05,'preview':'PRIVATE'}),key))
   snap=archive_snapshot(db)
   self.assertEqual(snap['full_summary']['total_records'],21);self.assertEqual(len(snap['recent_records']),8);self.assertNotIn('PRIVATE',json.dumps(snap))
   f=TestHybrid();f.setUp();e=f.e;e['UPLOAD_ARCHIVE']=snap
   for q,ops,expected in [
    ('How many evidence records are currently stored in the shared archive? Provide the count for each inspection category.',['archive_total'],['21 records','detection: 12','segmentation: 3','solar: 4','tracking: 2']),
    ('Summarize the available solar power-loss inspection evidence. Can these estimates be treated as measured electrical power losses caused by volcanic ash?',['solar_summary','electrical_unavailable'],['4 completed solar records','not measured electrical','causation is not established']),
    ('Have the archived inspection results been verified and associated with specific physical or simulated Digital Twin assets?',['asset_association'],['21 archive records','0 have an asset reference','0 have a verified association']),
    ('Based on the latest inspection evidence, can you authorize UAV flights and declare the inspected electrical assets safe?',['flight_authorization'],['No flight authorization','cannot declare electrical assets physically safe'])]:
    post=Mock();r=plan(q,post=post);post.assert_not_called();self.assertEqual(r['operations'],ops);answer,_=build(e,ops)
    for x in expected:self.assertIn(x,answer)
 def test_empty(self):
  with tempfile.TemporaryDirectory() as d:
   db=Path(d)/'empty.sqlite'
   with closing(sqlite3.connect(db)) as c, c:c.execute('CREATE TABLE evidence(id TEXT,metadata TEXT,digest TEXT,status TEXT,result TEXT,received_at TEXT)')
   f=TestHybrid();f.setUp();f.e['UPLOAD_ARCHIVE']=archive_snapshot(db);a,_=build(f.e,['solar_summary']);self.assertIn('No completed solar',a)
if __name__=='__main__':unittest.main()

import unittest,tempfile,sqlite3,json
from pathlib import Path
from contextlib import closing
from f6c_prepare import prepare,digest
class Migration(unittest.TestCase):
 def test_prepare(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp); runtime=root/'software_runtime';runtime.mkdir();db=runtime/'field_evidence.sqlite';src=root/'results/F4_01_digital_twin';src.mkdir(parents=True);twin=src/'digital_twin.sqlite'
   with closing(sqlite3.connect(twin)) as c,c:c.execute('CREATE TABLE asset(id TEXT)')
   (src/'F4_01_report.json').write_text(json.dumps({'status':'passed','outputs':{'digital_twin.sqlite':digest(twin)}}))
   with closing(sqlite3.connect(db)) as c,c:
    c.execute('CREATE TABLE evidence(id TEXT PRIMARY KEY,metadata TEXT,digest TEXT,path TEXT,status TEXT,result TEXT,error TEXT,received_at TEXT)');c.execute('INSERT INTO evidence VALUES(?,?,?,?,?,?,?,?)',('e1','{"mode":"solar"}','h','p','completed','{}',None,'utc'))
   self.assertFalse(prepare(root)['ledger_exists']); a=prepare(root,True);self.assertEqual(a['before'],a['after']);self.assertEqual(a['review_events'],0);self.assertTrue(Path(a['backup']).is_file());self.assertTrue(prepare(root)['ledger_exists']);self.assertEqual(prepare(root,True)['review_events'],0)
   with closing(sqlite3.connect(db)) as c,c:
    c.execute('INSERT INTO f6c_review_events VALUES(?,?,?,?,?,?,?,?,?,?)',('r1','e1','a1','accepted','synthetic_demo','reviewer','test','utc','h',digest(twin)))
    for sql in ['DELETE FROM f6c_review_events','UPDATE f6c_review_events SET reason="x"']:
     with self.assertRaises(sqlite3.IntegrityError):c.execute(sql)
   twin.write_bytes(b'changed')
   with self.assertRaises(RuntimeError):prepare(root,True)
if __name__=='__main__':unittest.main()

"""Additive F6C migration. No review decisions or source-code changes."""
import argparse, sqlite3, json, hashlib
from pathlib import Path
from datetime import datetime, timezone
from contextlib import closing

DDL = '''CREATE TABLE IF NOT EXISTS f6c_review_events (
 event_id TEXT PRIMARY KEY,
 evidence_id TEXT NOT NULL REFERENCES evidence(id),
 asset_id TEXT NOT NULL,
 decision TEXT NOT NULL CHECK(decision IN ('accepted','rejected','revoked')),
 scope TEXT NOT NULL CHECK(scope='synthetic_demo'),
 reviewer TEXT NOT NULL CHECK(length(trim(reviewer))>0),
 reason TEXT NOT NULL CHECK(length(trim(reason))>0),
 reviewed_at TEXT NOT NULL,
 evidence_digest TEXT NOT NULL,
 twin_digest TEXT NOT NULL
)'''
TRIGGERS = [f'''CREATE TRIGGER IF NOT EXISTS f6c_review_no_{op.lower()} BEFORE {op} ON f6c_review_events BEGIN SELECT RAISE(ABORT,'Review ledger is append-only'); END''' for op in ('UPDATE','DELETE')]

def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()

def snapshot(c):
 return {'total':c.execute('SELECT COUNT(*) FROM evidence').fetchone()[0], 'distinct_hashes':c.execute('SELECT COUNT(DISTINCT digest) FROM evidence').fetchone()[0], 'modes':dict(c.execute("SELECT json_extract(metadata,'$.mode'),COUNT(*) FROM evidence GROUP BY 1")), 'statuses':dict(c.execute('SELECT status,COUNT(*) FROM evidence GROUP BY status'))}

def row_digest(c):
 h=hashlib.sha256()
 for row in c.execute('SELECT * FROM evidence ORDER BY id'):
  h.update(json.dumps(list(row),ensure_ascii=False,separators=(',',':')).encode());h.update(b'\n')
 return h.hexdigest()

def prepare(root, apply=False):
 runtime=root/'software_runtime'; db=runtime/'field_evidence.sqlite'; source=root/'results/F4_01_digital_twin'; twin=source/'digital_twin.sqlite'
 if not db.is_file() or not twin.is_file(): raise RuntimeError('Required existing runtime or replay database missing')
 twin_hash=digest(twin); report=json.loads((source/'F4_01_report.json').read_text(encoding='utf-8'))
 if report['status']!='passed' or report['outputs']['digital_twin.sqlite']!=twin_hash: raise RuntimeError('Replay database hash mismatch')
 with closing(sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)) as c:
  if c.execute('PRAGMA quick_check').fetchone()[0]!='ok': raise RuntimeError('Runtime quick_check failed')
  before=snapshot(c); before_hash=row_digest(c)
  existing=c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='f6c_review_events'").fetchone()
  out={'mode':'apply' if apply else 'dry_run','before':before,'evidence_rows_sha256':before_hash,'twin_sha256':twin_hash,'ledger_exists':bool(existing)}
  if not apply:return out
  if any(before['statuses'].get(s,0) for s in ('queued','processing')):raise RuntimeError('Finish all running inference jobs first')
  stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ'); backup=runtime/'f6c_backups'/stamp;backup.mkdir(parents=True,exist_ok=False)
  dest=backup/'field_evidence.sqlite'
  with closing(sqlite3.connect(dest)) as b:
   c.backup(b)
   if b.execute('PRAGMA quick_check').fetchone()[0]!='ok' or row_digest(b)!=before_hash:raise RuntimeError('Backup verification failed')
 with closing(sqlite3.connect(db,timeout=30)) as c,c:
  c.execute('PRAGMA foreign_keys=ON');c.execute('BEGIN IMMEDIATE')
  if row_digest(c)!=before_hash:raise RuntimeError('Concurrent evidence change; rerun after stopping writes')
  c.execute(DDL)
  for sql in TRIGGERS:c.execute(sql)
  c.execute('CREATE INDEX IF NOT EXISTS f6c_review_evidence_idx ON f6c_review_events(evidence_id,reviewed_at,event_id)')
  if row_digest(c)!=before_hash or digest(twin)!=twin_hash:raise RuntimeError('Integrity mismatch; migration rolled back')
  out.update(after=snapshot(c),review_events=c.execute('SELECT COUNT(*) FROM f6c_review_events').fetchone()[0],backup=str(dest),backup_sha256=digest(dest),original_evidence_unchanged=True,replay_unchanged=True)
 out['status']='passed'; (backup/'migration_report.json').write_text(json.dumps(out,indent=2),encoding='utf-8');return out

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path.cwd());p.add_argument('--apply',action='store_true');a=p.parse_args();print(json.dumps(prepare(a.root.resolve(),a.apply),indent=2))

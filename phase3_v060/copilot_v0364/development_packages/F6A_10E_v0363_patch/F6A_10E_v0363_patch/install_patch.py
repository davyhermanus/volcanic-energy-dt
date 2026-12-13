import hashlib,json,sys,shutil
from pathlib import Path
from datetime import datetime
here=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path.cwd()
target=root/'software'; manifest=json.loads((here/'manifest.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for n,m in manifest.items():
 p=target/n; actual=sha(p) if p.exists() else None
 if actual!=m['before']:raise SystemExit(f'Baseline mismatch: {n}; no changes made')
 if sha(here/'software'/n)!=m['after']:raise SystemExit(f'Patch hash mismatch: {n}; no changes made')
backup=root/'patch_backups'/('v0362_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f'));backup.mkdir(parents=True)
for n,m in manifest.items():
 if m['before'] is not None:shutil.copy2(target/n,backup/n)
try:
 for n in manifest:shutil.copy2(here/'software'/n,target/n)
 for n,m in manifest.items():
  if sha(target/n)!=m['after']:raise RuntimeError(n)
except Exception:
 for n,m in manifest.items():
  if m['before'] is None:(target/n).unlink(missing_ok=True)
  else:shutil.copy2(backup/n,target/n)
 raise
print('PATCH INSTALLED; backup:',backup)

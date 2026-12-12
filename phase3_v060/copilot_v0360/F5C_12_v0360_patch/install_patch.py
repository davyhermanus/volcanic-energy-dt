"""Run from research root after stopping Streamlit and FastAPI."""
from pathlib import Path
import hashlib, shutil, datetime, sys, json
root=Path.cwd();src=Path(__file__).resolve().parent;target=root/'software'
expected=json.loads((src/'baseline_hashes.json').read_text());replace=('server.py','command_centre.py');new=('query_planner.py','response_builder.py','test_f5c_v0360.py')
for n,h in expected.items():
 f=target/n
 if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest()!=h:sys.exit('STOP: baseline checksum mismatch: '+str(f))
for n in new:
 if (target/n).exists():sys.exit('STOP: new file already exists: '+n)
for line in (src/'SHA256SUMS.txt').read_text().splitlines():
 h,n=line.split('  ',1)
 if hashlib.sha256((src/n).read_bytes()).hexdigest()!=h:sys.exit('STOP: patch checksum mismatch: '+n)
for n in (*replace,*new):compile((src/n).read_text(encoding='utf-8'),n,'exec')
backup=root/('software_backup_F5C_v0350_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f'));backup.mkdir()
for n in expected:shutil.copy2(target/n,backup/n)
try:
 for n in (*replace,*new):shutil.copy2(src/n,target/n)
except Exception:
 for n in replace:shutil.copy2(backup/n,target/n)
 for n in new:(target/n).unlink(missing_ok=True)
 raise
print('Installed Copilot v0.3.6.0. Backup:',backup)
print('Run: cd software && python -m unittest test_f5c_v0360 -v')

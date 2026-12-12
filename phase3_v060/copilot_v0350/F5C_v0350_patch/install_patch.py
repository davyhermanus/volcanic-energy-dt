from pathlib import Path
import hashlib, shutil, datetime, sys
root=Path.cwd();src=Path(__file__).resolve().parent;target=root/'software'
expected={'server.py': '2a73ad8df96ceb6d676b6e5455e47272c0c043725a585cbc3ee61beced353e7c', 'hybrid.py': 'eaca22b7e50a827af9c0c6a0ab53532d22b0031304a817059c8ca4160916cbd3', 'command_centre.py': '9094ffea2a1287200e901bbfb001e903f397fe8a9d5763650f27c93ebef45b22'}
new=('semantic_router.py','test_f5c_v0350.py')
for n,h in expected.items():
 f=target/n
 if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest()!=h:sys.exit('STOP: source differs from audited v0.3.4.8: '+str(f))
for n in new:
 if (target/n).exists():sys.exit('STOP: new file already exists: '+n)
for n in (*expected,*new):compile((src/n).read_text(encoding='utf-8'),n,'exec')
backup=root/('software_backup_F5C_v0348_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f'));backup.mkdir()
for n in expected:shutil.copy2(target/n,backup/n)
try:
 for n in (*expected,*new):shutil.copy2(src/n,target/n)
except Exception:
 for n in expected:shutil.copy2(backup/n,target/n)
 for n in new:(target/n).unlink(missing_ok=True)
 raise
print('Installed Copilot v0.3.5.0. Backup:',backup)

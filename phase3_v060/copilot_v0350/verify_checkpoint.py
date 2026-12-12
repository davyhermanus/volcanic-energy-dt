"""Check file integrity and optionally compare all five local application patch files."""
import argparse, hashlib, sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--research-root',type=Path);a=p.parse_args()
r=Path(__file__).resolve().parent
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
lines=(r/'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines()
for line in lines:
    expected,name=line.split('  ',1);f=r/name
    if not f.is_file() or sha(f)!=expected:sys.exit('STOP: checkpoint checksum mismatch: '+name)
print(f'PASS: {len(lines)} checkpoint checksums')
if a.research_root:
    names=['server.py','hybrid.py','command_centre.py','semantic_router.py','test_f5c_v0350.py']
    for name in names:
        f=a.research_root/'software'/name
        if not f.is_file() or sha(f)!=sha(r/'F5C_v0350_patch'/name):sys.exit('STOP: local software differs: '+str(f))
    print('PASS: all 5 local v0.3.5.0 source files match checkpoint')

from pathlib import Path
import argparse, hashlib, json, sys
p=Path(__file__).resolve().parent
a=argparse.ArgumentParser(); a.add_argument('--live',type=Path); args=a.parse_args()
m=json.loads((p/'manifest.json').read_text()); errors=[]
for name,expected in m['files'].items():
    paths=[p/name]
    if args.live and name.startswith('software/'): paths.append(args.live/name[len('software/'):])
    for f in paths:
        ok=f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest()==expected
        print(('PASS' if ok else 'FAIL')+': '+str(f))
        if not ok: errors.append(str(f))
print('CHECKPOINT PASS' if not errors else 'CHECKPOINT FAILED');sys.exit(bool(errors))

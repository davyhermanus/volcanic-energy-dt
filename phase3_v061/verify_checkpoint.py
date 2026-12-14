from pathlib import Path
import argparse, hashlib, json
p=Path(__file__).resolve().parent
a=argparse.ArgumentParser();a.add_argument('--live',type=Path);args=a.parse_args()
for name,expected in json.loads((p/'source_hashes.json').read_text()).items():
 for root in [p/'software']+([args.live] if args.live else []):
  f=root/name
  if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest()!=expected: raise SystemExit(f'FAIL: {f}')
  print(f'PASS: {f}')
print('Checkpoint source verification PASS')

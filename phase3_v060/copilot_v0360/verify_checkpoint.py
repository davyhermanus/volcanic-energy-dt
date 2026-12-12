import argparse,hashlib,json
from pathlib import Path
p=Path(__file__).resolve().parent
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def main():
 a=argparse.ArgumentParser();a.add_argument('--research-root',type=Path,required=True);r=a.parse_args().research_root
 lines=(p/'SHA256SUMS.txt').read_text().splitlines()
 for line in lines:
  h,n=line.split('  ',1)
  if sha(p/n)!=h:raise SystemExit('STOP checkpoint mismatch: '+n)
 print(f'PASS: {len(lines)} checkpoint checksums')
 m=json.loads((p/'evaluation/manifest.json').read_text())
 for n,h in m['source_hashes'].items():
  if sha(r/'software'/n)!=h:raise SystemExit('STOP local source mismatch: '+n)
 print('PASS: all 6 local source files match evaluation manifest')
if __name__=='__main__':main()

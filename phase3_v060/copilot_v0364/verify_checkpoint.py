from pathlib import Path
import hashlib
p=Path(__file__).resolve().parent
n=0
for line in (p/'SHA256SUMS.txt').read_text().splitlines():
    digest,name=line.split('  ',1)
    assert hashlib.sha256((p/name).read_bytes()).hexdigest()==digest,name
    n+=1
print(f'PASS: {n} file hashes')

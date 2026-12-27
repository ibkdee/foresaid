"""Download source files at pinned public GitHub revisions; requires internet."""
from pathlib import Path
import csv,urllib.request,urllib.parse,hashlib
P=Path(__file__).parent
(P/'forms').mkdir(exist_ok=True)
for row in csv.DictReader((P/'sources.csv').open()):
 f=P/'forms'/row['name']
 if not f.exists():
  url=urllib.parse.quote(row['url'],safe=':/')
  with urllib.request.urlopen(url,timeout=60) as r: b=r.read()
  f.write_bytes(b)
 assert hashlib.sha256(f.read_bytes()).hexdigest()==row['sha256'],f
print('All source hashes verified.')

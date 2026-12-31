"""Run the site's own publisher against captured files only.  usage: run_batch.py INTAKE_DIR  (run twice for six posts)"""
import hashlib, json, os, pickle, runpy, sys
from datetime import datetime, timezone
from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.dont_write_bytecode = True; sys.path.insert(0, str(R/'scripts'))
raws = pickle.load(open(Path(sys.argv[1])/'raw.pkl', 'rb')); norm = {k.rstrip('/'): v for k, v in raws.items()}
import manual_property_transport as t
def fetch(u):
    v = norm.get(u.rstrip('/'))
    if v is None: raise ValueError('Not captured for this manual batch: '+u[:120])
    t.OBSERVATIONS[u] = {'url': u, 'finalUrl': u, 'status': 200, 'checkedAt': datetime.now(timezone.utc).isoformat(), 'bytes': len(v), 'sha256': hashlib.sha256(v).hexdigest()}
    return v
def feed(u): raise ValueError('Feed not polled in this manual photo batch')
t.fetch, t.feed_fetch = fetch, feed
os.environ['LOL_PREPARED_ONLY'] = '1'; sys.argv = ['x']
runpy.run_path(str(R/'scripts/manual_property_catchup.py'), run_name='__main__')
p = R/'operations/publisher-state.json'; p.write_text(json.dumps(json.loads(p.read_text()), separators=(',', ':')))
r = json.loads((R/'operations/latest-run.json').read_text()); print('RESULT', r['status'])
for a in r['articles']: print(' NEW', a['url'], a['title'])
for b in r.get('publicationBlocks') or []: print(' HELD', b.get('title'), '|', b['reason'])

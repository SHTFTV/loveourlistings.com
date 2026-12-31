"""Record a batch as live. Run ONLY after every page was really opened and checked on the live site."""
import sys,json; from pathlib import Path; from datetime import datetime,timezone
R=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(R/'scripts')); sys.dont_write_bytecode=True
import verify_property_publication as v
r=json.loads((R/'operations/latest-run.json').read_text())
if r.get('queueProgress'): r['queueProgress'].update(publicationOutcome='published-and-verified',verifiedPublicationsThisRun=len(r['articles']))
r.update(status='published-and-verified-with-blockers' if r.get('publicationBlocks') or any(s['status']=='error' for s in r['sources']) else 'published-and-verified',productionVerified=True,verifiedAt=datetime.now(timezone.utc).isoformat(),verificationMethod='Live pages opened in a browser: status, publication time, CTA, photo dimensions, journal, manifest, feed, section page, homepage and sitemap')
s=json.loads((R/'operations/publisher-state.json').read_text()); s['runs'][-1].update(r)
(R/'operations/publisher-state.json').write_text(json.dumps(s,separators=(',',':'))); (R/'operations/latest-run.json').write_text(json.dumps(r,indent=2)+'\n')
v.write_status(R,s,r); v.record_results(R,r,'done'); print('recorded',len(r['articles']))

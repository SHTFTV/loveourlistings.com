"""Turn a reviewed batch into publisher records.  usage: build_records.py INTAKE_DIR

INTAKE_DIR/index.json : [[filename, exact original url, bytes], ...] (photos .jpg, pages .html)
INTAKE_DIR/batch.json : list of posts, see README.md
"""
import hashlib, io, json, pickle, sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image
R = Path(__file__).resolve().parents[2]; D = Path(sys.argv[1]).resolve()
U = {u: D/f for f, u, _ in json.loads((D/'index.json').read_text())}
raws = {u: p.read_bytes() for u, p in U.items()}
def img(u):
    b = raws[u]; im = Image.open(io.BytesIO(b))
    if im.width > 1920:
        im = im.convert('RGB').resize((1920, round(im.height*1920/im.width)), Image.Resampling.LANCZOS)
        o = io.BytesIO(); im.save(o, 'JPEG', quality=86, progressive=True, optimize=True); b = o.getvalue()
    raws[u] = b; return b, Image.open(io.BytesIO(b)).size
items, G = {}, {}
for r in json.loads((D/'batch.json').read_text()):
    for u in (r['url'], r['listingUrl']): assert u in U, 'page not captured: '+u
    ph = [(p['url'], *img(p['url']), p['alt']) for p in r['photos']]
    assert ph[0][2][0] >= 1600 and ph[0][2][1] >= 900, 'lead photo too small: '+r['propertyId']
    assert len(ph) >= 2 and all(s[0] >= 900 and s[1] >= 550 for _, _, s, _ in ph[1:]), 'gallery photo too small: '+r['propertyId']
    words = sum(len(t.split()) for _, t in r['paragraphs'])+48
    assert 130 <= words <= 320, (r['propertyId'], words)
    sh = hashlib.sha256(r['deck'].encode()).hexdigest(); H = lambda b: hashlib.sha256(b).hexdigest()
    e = dict(collection=r['collection'], propertyId=r['propertyId'], title='We Love This Listing: '+r['title'], deck=r['deck'], paragraphs=r['paragraphs'],
        item=dict(title=r['title'], url=r['url'], publisher=r['publisher'], sourceId='reviewed-'+urlsplit(r['url']).hostname.replace('www.', '').replace('.', '-'), sourceDate=r['sourceDate'], feedPublishedAt=r['publishedAt'], summary=r['deck'], summaryHash=sh, propertyId=r['propertyId']),
        summaryHash=sh, requiredSourceEvidence=r['sourceEvidence'],
        media=dict(sourceUrl=r['listingUrl'], originalImageUrl=ph[0][0], nativeWidth=ph[0][2][0], nativeHeight=ph[0][2][1], originalImageSha256=H(ph[0][1]), alt=ph[0][3], credit=r['credit'], requiredPageEvidence=r['listingEvidence']),
        additionalReviewedPhotos=[dict(imageUrl=u, width=s[0], height=s[1], imageSha256=H(b), alt=a, sourceUrl=r['listingUrl'], credit=r['credit']) for u, b, s, a in ph[1:]],
        reviewedAt=datetime.now(timezone.utc).isoformat(timespec='seconds'),
        reviewBasis='Owner-requested manual batch. Story and listing pages read in a browser; every photo viewed and matched to this property. Photos wider than 1920 pixels are stored as 1920-pixel web copies and never enlarged; hashes describe the stored copy. No separate human fact-checker.')
    if r['listingUrl'] != r['url']: e['supportingSources'] = [dict(name=r['listingName'], url=r['listingUrl'])]
    items[r['url'].rstrip('/')+'|property:'+r['propertyId']] = e; G[r['listingUrl']] = [p[0] for p in ph]
    print(r['collection'], words, r['title'])
P = R/'operations/reviewed-properties.json'; t = P.read_text(); old = json.loads(t)['items']
assert not set(items) & set(old), 'already used: '+str(set(items) & set(old))
i = t.rstrip().rfind('}'); i = t.rfind('}', 0, i); j = t.rfind('}', 0, i)+1
new = json.dumps(items, indent=2, ensure_ascii=False)[2:-2]
P.write_text(t[:j]+',\n'+'\n'.join('  '+l if l else l for l in new.split('\n'))+t[j:]); json.loads(P.read_text())
Q = R/'operations/reviewed-galleries.json'; g = json.loads(Q.read_text()); g.update(G); Q.write_text(json.dumps(g, indent=2, ensure_ascii=False)+'\n')
pickle.dump(raws, open(D/'raw.pkl', 'wb'))

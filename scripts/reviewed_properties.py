"""Reviewed, fingerprint-bound property copy and exact-property media exceptions."""
import hashlib,html,json,re
from datetime import datetime,timedelta
from urllib.parse import urlsplit
from property_media import resolve,get,MediaUnavailable
from rss_runtime import canonical

def load(root):
 p=root/'operations/reviewed-properties.json'
 return json.loads(p.read_text()).get('items',{}) if p.exists() else {}

def source_key(item):
 key=canonical(item['url']);property_id=item.get('propertyId')
 if property_id:
  if not re.fullmatch(r'[a-z0-9-]{1,100}',property_id):raise ValueError('Canonical property ID invalid')
  key+='|property:'+property_id
 return key

def record_for(item,records):
 if item.get('propertyId'):
  r=next((r for r in records.values() if r.get('propertyId')==item['propertyId'] and r.get('item',{}).get('url')==item['url']),None)
 else:r=records.get(item['url'])
 if r and r['summaryHash']!=item['summaryHash']:raise ValueError('Reviewed property source changed; fresh factual review required')
 return r

def reviewed_media(item,root,record,fetch=get):
 if record.get('originalIllustration'):raise MediaUnavailable('Illustrations disabled. Supply photos from the exact property listing.')
 if record.get('reviewRequired'):raise MediaUnavailable(record.get('holdReason','Explicit source permission review required'))
 m=record['media'];raw=fetch(m['sourceUrl']);text=raw.decode('utf8','replace')
 if re.search(r'no (?:part|portion) .{0,100}(?:reproduc|republish)|reproduction (?:is )?(?:strictly )?prohibited',re.sub('<[^>]+>',' ',text),re.I):raise MediaUnavailable('Source expressly restricts reproduction; review required')
 for evidence in m['requiredPageEvidence']:
  if evidence not in text:raise MediaUnavailable('Reviewed exact-property media evidence changed')
 if m.get("reviewedFrames"):
  from listing_photos import verified_frames
  if m["sourceUrl"] != item["url"] or record.get("additionalReviewedPhotos") or "nativeWidth" in m or "nativeHeight" in m:
   raise MediaUnavailable("Cannot substitute a different source or replace pinned media")
  frames=verified_frames(text,item["url"],m)
  # Probe only page-confirmed originals. The resolver decodes, checks the native
  # minimum, hashes both files and stores the final dimensions with the article.
  for frame in frames:
   metadata='<meta property="og:image" content="'+html.escape(frame,quote=True)+'"><meta property="og:image:alt" content="'+html.escape(m['alt'],quote=True)+'">'
   try:
    result=resolve(item["url"],root,fetch=fetch,raw=metadata,publisher=m['credit'])
   except MediaUnavailable:
    continue
   if result["originalImageUrl"] != frame or result["originalWidth"] < 1600 or result["originalHeight"] < 900:
    raise MediaUnavailable("Original listing photo failed validation")
   result.update(sourceImageAlt=m['alt'],sourcePageSha256=hashlib.sha256(raw).hexdigest(),selection='reviewed-listing-gallery-native',pairedNewsSource=item['url'],reviewedAt=record['reviewedAt'])
   return result
  raise MediaUnavailable("No reviewed original meets 1600x900")
 # This one reviewed URL requests source-declared dimensions with enlarging disabled.
 metadata='<meta property="og:image" content="'+html.escape(m['originalImageUrl'],quote=True)+'"><meta property="og:image:alt" content="'+html.escape(m['alt'],quote=True)+'">'
 result=resolve(m['sourceUrl'],root,fetch=fetch,raw=metadata,publisher=m['credit'],crop_box=m.get('cropBox'))
 if result['originalWidth']!=m['nativeWidth'] or result['originalHeight']!=m['nativeHeight']:raise MediaUnavailable('Reviewed native source dimensions changed')
 result.update(sourceImageAlt=m['alt'],sourcePageSha256=hashlib.sha256(raw).hexdigest(),selection='reviewed-same-property-original-declared-dimensions-no-enlargement',pairedNewsSource=item['url'],reviewedAt=record['reviewedAt'])
 return result

def manual_candidates(root,sop,now,fetch=get,*,stored_keys=(),stored_hashes=(),intake_stats=None):
 """Only reviewed manifest records with current original-page evidence enter intake."""
 candidates=[];blocks=[]
 for url,r in load(root).items():
  if 'item' not in r:continue
  try:
   item=dict(r['item'])
   if (not r.get('propertyId') and item['url']!=url) or item.get('propertyId')!=r.get('propertyId') or r['collection'] not in sop['collections']:raise ValueError('Reviewed property identity/category mismatch')
   source_url=item['url']
   if urlsplit(source_url).scheme!='https':raise ValueError('Original public HTTPS source required')
   record_for(item,{url:r});key=source_key(item)
   if hashlib.sha256(item['summary'].encode()).hexdigest()!=item['summaryHash']:raise ValueError('Reviewed factual source fingerprint mismatch')
   date=datetime.fromisoformat(item['feedPublishedAt'])
   if date.tzinfo is None or date>now+timedelta(minutes=5):raise ValueError('Reviewed source date invalid or future')
   # Archive entries are retained for provenance and media repair. They
   # should never consume the source's request budget for new submissions.
   if key in stored_keys or item['summaryHash'] in stored_hashes:
    if intake_stats is not None:intake_stats['alreadyStored']+=1
    continue
   if now.date()-date.date()>timedelta(days=sop['lookbackDays']):
    if intake_stats is None:raise ValueError('Reviewed property source outside current lookback')
    intake_stats['expired']+=1
    continue
   page=fetch(source_url).decode('utf8','replace');text=html.unescape(re.sub('<[^>]+>',' ',page));text=' '.join(text.split())
   for excerpt in r['requiredSourceEvidence']:
    if excerpt not in page and excerpt not in text:raise ValueError('Reviewed original property facts changed; fresh review required')
   item.update(collection=r['collection'],priority=0,sourcePageSha256=hashlib.sha256(page.encode()).hexdigest(),intake='reviewed-original-property-source')
   candidates.append(item)
  except Exception as e:blocks.append({'sourceUrl':r.get('item',{}).get('url',url),'propertyId':r.get('propertyId'),'collection':r.get('collection'),'title':r.get('title',url),'reason':str(e)})
 return candidates,blocks

"""Existing source-led journal publisher with durable isolated outcomes."""
import json,re,hashlib,os,html
from email.utils import format_datetime
from pathlib import Path
from datetime import datetime,timedelta,timezone
from zoneinfo import ZoneInfo
from urllib.parse import urlsplit
from rss_runtime import get,parse_feed,canonical,FETCHED_URLS
from property_media import resolve as resolve_media,MediaUnavailable
from property_evidence import recover as recover_evidence
from listing_photos import require_photo, listing_gallery
from queue_progress import decision,fair_candidates,progress
from automatic_trigger import verify as verify_automatic_trigger
from reviewed_properties import load as load_reviewed,record_for,reviewed_media,manual_candidates,source_key
ROOT=Path(__file__).resolve().parents[1];UTC=timezone.utc
E=lambda x:html.escape(str(x),quote=True)
PROPERTY_TYPES=r'\b(?:inside|home|house|mansion|estate|compound|townhouse|penthouse|tudor|cottage|residence|retreat|castle|manor|tower|conversion)\b'
ILLUSTRATION_DISCLOSURE_HTML='<p class="lol-note">Original illustration — not the property</p>'
def reviewed_media_retry(item, records, row):
 record=records.get(source_key(item)) if item.get('propertyId') else records.get(item['url'])
 if not record or not record.get('media') or record.get('summaryHash')!=item['summaryHash']:
  return None,False
 revision=hashlib.sha256(json.dumps(record,sort_keys=True).encode()).hexdigest()
 previous=row.get('reviewedMediaRevision')
 if item.get('propertyId') and not previous and row.get('lastAttemptAt'):
  # Older multi-property queue entries did not store a revision. Only a later
  # independent review can reopen their cooldown or exhausted retry budget.
  try:changed=datetime.fromisoformat(record['reviewedAt'])>datetime.fromisoformat(row['lastAttemptAt'])
  except (KeyError,TypeError,ValueError):changed=False
  return revision,changed
 return revision,revision!=previous

def category(item):
 t=(item['title']+' '+item['summary'][:750]).lower()
 if '/art-collectibles/' in item.get('url',''):return None
 if 'sotheby' in item['publisher'].lower() and not item['title'].lower().startswith('inside '):return None
 classification_title=re.sub(r'\b(?:on|hits|hit) the market\b','',item['title'],flags=re.I)
 if re.search(r'\b(?:market|sales|prices|painting|museum|competition|design trends|lighting|color chart|art of display)\b',classification_title,re.I):return None
 if item.get('sourceId')=='countrylife-property' and re.search(r'\b(?:homes|houses|properties|discount|opportunists|mortgage|buyers|tax|budget|guide)\b',item['title'],re.I):return None
 if not re.search(PROPERTY_TYPES,item['title'],re.I):return None
 if re.search(r'\bpenthouse\b',t):return 'penthouses'
 if re.search(r'\b(?:ranch|equestrian)\b',t):return 'ranches'
 if any(float(m.replace(',',''))>=10 for m in re.findall(r'\b(\d[\d,]*(?:\.\d+)?)\s*[- ]\s*acres?\b',t)):return 'acreage'
 if re.search(r'waterfront|oceanfront|beachfront|lakefront|lakeside|ocean.view|coast|malibu',t):return 'waterfront'
 return 'mansions'
def feature(item,collection,now,sop,sourceImage=None,reviewed=None):
 require_photo(sourceImage)
 title=item['title'];text=item['summary'];publisher=item['publisher'];sourceDate=item['sourceDate'];paragraphs=[];writer={}
 if reviewed and not reviewed.get('mediaOnly'):
  heading=reviewed['title'];deck=reviewed['deck'];paragraphs=[tuple(x) for x in reviewed['paragraphs']];writer={'method':'reviewed-source-specific-copy','reviewedAt':reviewed['reviewedAt'],'summaryHash':reviewed['summaryHash'],'reviewBasis':reviewed['reviewBasis']}
 elif re.search(r'Inside .*La Paloma',title,re.I):
  heading='We Love This Listing: La Paloma’s restored Montecito character'
  architect=re.search(r'by architect (.*?) and restored',text,re.I);restorer=re.search(r'and designer (.*?),',text,re.I)
  if not architect or not restorer:raise ValueError('Architectural attribution could not be extracted safely')
  deck='A Montecito property story makes the case for character that survives a new chapter.'
  paragraphs=[('The story behind the house',f"{publisher}’s {sourceDate} feature identifies an early twentieth-century design by {architect[1]} and later restoration and expansion by {restorer[1]}. Those are source-reported architectural credits, not an inspection or an interview conducted by this magazine."),('Why we love this listing','A grand house can make an entrance. The more interesting question is what remains inviting after that first impression. Here, the appeal is the relationship between inherited character and later decisions: a home can gain another chapter without treating its history as a decorative label.'),('Look beyond the first photograph','For a property like this, we would read circulation, garden connections and everyday rooms alongside the formal spaces. Restoration is a reason to look more closely, not a substitute for current property documents or a qualified review of condition. The original feature supplies the reported detail and credited photography.')]
 elif 'observatory' in title.lower() and 'malibu' in (title+' '+text).lower():
  if not re.search(r'ocean.view',text,re.I):raise ValueError('Coastal setting not supported by source summary')
  heading='We Love This Listing: a Malibu home that looks up as well as out'
  deck='An ocean outlook and a private observatory put two very different kinds of sky in the same property story.'
  paragraphs=[('Two ways to enjoy the setting',f"In its {sourceDate} report, {publisher} describes a Malibu residence with an ocean outlook and a private observatory. That pairing is the reason for this coastal selection. The source calls it ocean-view; we are not turning that into a claim of direct frontage, beach ownership or shore access."),('Why we love this listing','The unusual room is a useful starting point, but the real appeal is the routine it suggests: time outside, a changing horizon and somewhere to look beyond the familiar view. A distinctive feature earns its place when it changes how a home might be enjoyed, rather than merely extending an inventory.'),('The practical reading','We would ask how the observatory and outdoor areas relate to the spaces used every day. Equipment, access, condition and local constraints belong in a specific property review. Follow the original publication for the reported design details, asking terms and photography; confirm present availability with the listing professional.')]
 else:
  if not re.search(PROPERTY_TYPES,title,re.I):raise ValueError('Not a supported individual property story')
  from property_writer import write_feature
  try:
   if len(item['summary'].split())<55 and not item.get('sourceEvidence'):item=recover_evidence(item,sop)
   draft=write_feature(item,collection,sop)
  except Exception as e:raise ValueError('Source-specific original writer required: '+str(e)) from None
  heading=draft['title'];deck=draft['deck'];paragraphs=[tuple(x) for x in draft['paragraphs']];writer=draft['writer']
 paragraphs.append(('Want to see your property here?','Have a home with a story worth sharing? Tell Love Our Listings what makes it distinctive, include the original listing link, and identify the listing professional and any photo permissions. Editorial selection and magazine advertising are separate enquiries.'))
 published=now.astimezone(ZoneInfo(sop['timezone'])).isoformat(timespec='seconds');digest=hashlib.sha256((item['url']+('|property:'+item['propertyId'] if item.get('propertyId') else '')).encode()).hexdigest()[:10];slug='we-love-'+collection+'-'+sourceDate+'-'+digest
 return {'slug':slug,'collection':collection,**({'deskLabel':reviewed['deskLabel']} if reviewed and reviewed.get('deskLabel') else {}),'title':heading,'deck':deck,'paragraphs':paragraphs,'source':{'name':publisher,'url':item['url'],'title':item['title'],'publishedAt':item['feedPublishedAt'],'sourceDate':sourceDate,'summaryHash':item['summaryHash'],'propertyId':item.get('propertyId'),'supportingSources':reviewed.get('supportingSources',[]) if reviewed else []},'publishedAt':published,'sourceImage':sourceImage,'writer':writer,'image':sourceImage['imageUrl'],'imageAlt':sourceImage.get('sourceImageAlt') or title,'imageCredit':sourceImage['credit'],'sopVersion':sop['version'],'method':'OpenAI source-grounded original feature with independent factual audit' if writer.get('provider') else 'Reviewed source-specific original editorial; no full source article republished'}
def desk_label(a):
 return a.get('deskLabel',a['collection']).upper()

def gallery_html(a):
 items=a.get('gallery') or []
 if not items:return ''
 parts=[]
 article_credit=a.get('imageCredit') or ''
 for g in items:
  credit=g.get('credit') or ''
  description=g.get('alt') or ''
  if description.startswith('Listing photograph '): description=''
  label=' · '.join(filter(None,[description,credit if credit!=article_credit else '']))
  caption=f'<figcaption>{E(label)}</figcaption>' if label else ''
  parts.append(f'<figure><img src="{g.get("localImageUrl") or g["imageUrl"]}" width="{g["width"]}" height="{g["height"]}" alt="{E(g.get("alt") or a["imageAlt"])}">{caption}</figure>')
 return '<div class="lol-gallery" aria-label="More photographs of this property">'+''.join(parts)+'</div>'
def kudos_html(a):
 source=a['source']
 return f'<aside class="lol-kudos"><img src="/images/love-logo-clean-v6.webp" alt="" width="28" height="36"><div><p>With thanks</p><p>{E(a["imageCredit"])}</p><p>First published by <a href="{E(source["url"])}">{E(source["name"])}</a>. Love Our Listings wrote this feature from that account.</p></div></aside>'
def render(a,origin):
 url=origin+('/editorial-preview/' if a.get('preview') else '/journal/')+a['slug']+'/';date=a['publishedAt'][:10];source=a['source'];schema={'@context':'https://schema.org','@type':'BlogPosting','headline':a['title'],'description':a['deck'],'datePublished':a['publishedAt'],'dateModified':a['publishedAt'],'author':{'@type':'Organization','name':'Love Our Listings'},'publisher':{'@type':'Organization','name':'Love Our Listings','logo':origin+'/images/love-logo-clean-v6.webp'},'mainEntityOfPage':url,'citation':[source['url']]+[s['url'] for s in source.get('supportingSources',[])] if source.get('supportingSources') else source['url'],'image':origin+a['image']}
 if a.get('preview'):
  schema.pop('datePublished',None);schema.pop('dateModified',None)
 schema_json=json.dumps(schema).replace('</','<\\/')
 return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">{'<meta name="robots" content="noindex,nofollow">' if a.get("preview") else ""}<title>{E(a['title'])} | Love Our Listings</title><meta name="description" content="{E(a['deck'])}"><link rel="canonical" href="{url}"><link rel="stylesheet" href="/magazine-article-v1.css"><link rel="stylesheet" href="/love-post-banners.css"><meta property="og:type" content="article"><meta property="og:site_name" content="Love Our Listings"><meta property="og:title" content="{E(a['title'])}"><meta property="og:description" content="{E(a['deck'])}"><meta property="og:url" content="{url}"><meta property="og:image" content="{origin+a['image']}"><meta name="twitter:card" content="summary_large_image"><script type="application/ld+json">{schema_json}</script></head><body class="lol-magazine"><header class="lol-journal-masthead"><a href="/"><img src="/images/love-logo-clean-v6.webp" alt="Love Our Listings" width="42" height="54">LOVE OUR LISTINGS</a><a href="/journal/">The journal ↗</a></header><nav class="lol-mag-nav"><a href="/collections/mansions">Mansions</a><a href="/collections/waterfront">At the Water</a><a href="/realtors">Markets</a><a href="/contact">Contact</a></nav><main><article class="lol-journal-article"><p class="lol-mag-kicker">WE LOVE THIS LISTING / {E(desk_label(a))}</p><h1>{E(a['title'])}</h1><p class="lol-deck">{E(a['deck'])}</p><p class="lol-note">{('Unpublished editorial preview — awaiting visual QA.' if a.get('preview') else 'Published '+date+'.')} Original source date: {source['sourceDate']}.</p><figure>{'<p class="lol-note">Original illustration — not the property</p>' if a.get("sourceImage",{}).get("isIllustration") else ""}<img src="{a['image']}" width="1600" height="900" alt="{E(a['imageAlt'])}"><figcaption>{E(a['imageCredit'])}. <a href="{E(a.get('sourceImage',{}).get('sourceUrl',source['url']))}">{("Story source; illustration is conceptual ↗" if a.get("sourceImage",{}).get("isIllustration") else "Original property image source ↗")}</a></figcaption></figure>{gallery_html(a)}{kudos_html(a)}<div class="lol-journal-body">{''.join('<section><h2>'+E(h)+'</h2><p>'+E(p)+'</p></section>' for h,p in a['paragraphs'])}<p><a href="mailto:colin@industryarmymarketing.com?subject=We%20Love%20This%20Listing%20Feature">Want to see your property here? ↗</a></p><h2>Source & dates</h2><p><a href="{E(source['url'])}" rel="noreferrer">{E(source['name'])}: original property story ↗</a></p>{''.join('<p><a href="'+E(s['url'])+'">'+E(s['name'])+' ↗</a></p>' for s in source.get('supportingSources',[]))}<p class="lol-note">Source published {source['sourceDate']}; {("this editorial preview is unpublished" if a.get("preview") else "this independent feature published "+date)}. Asking prices and property details belong to the source; current availability is not independently confirmed. No broker partnership, endorsement, sale result or permission to copy source imagery is implied.</p><p><a href="/collections/{a['collection']}">Explore the collection ↗</a> · <a href="/journal/">Read more stories ↗</a></p></div></article></main><footer class="lol-mag-footer"><div><a href="/">LOVE OUR LISTINGS</a><p>Extraordinary homes. Interesting people.</p></div><nav><a href="/journal/">The magazine</a><a href="/contact">Contact</a></nav><p>Independent source-led property editorial.<br>Powered by <a href="https://www.industryarmymarketing.com/" rel="nofollow">Industry Army Marketing</a></p></footer></body></html>'''

def validate(a):
 words=sum(len(p.split()) for _,p in a['paragraphs'])
 if not 130<=words<=320:raise ValueError('Feature word count outside validated range')
 if not a['source']['url'].startswith('https://'):raise ValueError('Original source required')
 if 'Want to see your property here?' not in str(a['paragraphs']):raise ValueError('Required feature CTA missing')
 return words

def prepared_copy(item,records,validated):
 if source_key(item) not in validated or item.get('intake')!='reviewed-original-property-source':return False
 try:record=record_for(item,records)
 except ValueError:return False
 return bool(record and not record.get('reviewRequired') and not record.get('mediaOnly')
             and all(record.get(k) for k in ('title','deck','paragraphs','media','requiredSourceEvidence','reviewedAt','reviewBasis')))

def daily_sections(cfg,state,curated,now):
 cadence=cfg.get('publicationCadence',{})
 limit=cadence.get('perCollectionDaily')
 if not limit:return {}
 zone=ZoneInfo(cadence['dayZone'])
 day=now.astimezone(zone).date()
 # Pending articles reserve slots until their existing verification finishes.
 rows={a['slug']:a for a in [*curated,*state['articles']]}
 return {c:sum(1 for a in rows.values() if a.get('collection')==c and datetime.fromisoformat(a['publishedAt'].replace('Z','+00:00')).astimezone(zone).date()==day) for c in cfg['collections']}

def main(root=ROOT,fetch=get,now=None):
 now=now or datetime.now(UTC);cfg=json.loads((root/'operations/site-sop.json').read_text());prior=json.loads((root/'operations/prior-posts.json').read_text());sp=root/'operations/publisher-state.json';state=json.loads(sp.read_text()) if sp.exists() else {'schemaVersion':1,'runs':[],'articles':[],'quarantine':[],'discovery':[]}
 urls={canonical(u) for p in prior for u in p['sourceUrls'] if u.startswith('https://')};urls.update(source_key(a['source']) for a in state['articles'])
 curated_path=root/'operations/curated-journal.json'
 if curated_path.exists():
  urls.update(canonical(a['sourceUrl']) for a in json.loads(curated_path.read_text()))
 hashes={a['source']['summaryHash'] for a in state['articles']};report={'startedAt':now.isoformat(),'sopVersion':cfg['version'],'sotLoad':{'canonicalSource':'https://github.com/SHTFTV/loveourlistings.com/blob/main/operations/site-sop.json','version':cfg['version'],'sha256':hashlib.sha256((root/'operations/site-sop.json').read_bytes()).hexdigest(),'sourceCommit':os.environ.get('LOADED_SOURCE_COMMIT'),'trigger':os.environ.get('GITHUB_EVENT_NAME','local-test')},'runUrl':os.environ.get('GITHUB_SERVER_URL','https://github.com')+'/'+os.environ.get('GITHUB_REPOSITORY','SHTFTV/loveourlistings.com')+'/actions/runs/'+os.environ.get('GITHUB_RUN_ID','local-test'),'sources':[],'articles':[],'duplicates':0,'quarantined':0,'discovered':0,'productionVerified':False};candidates=[]
 report['automaticTriggerProof']=verify_automatic_trigger(now=now)
 counts=daily_sections(cfg,state,json.loads(curated_path.read_text()) if curated_path.exists() else [],now)
 if counts:report['reservedBySectionAtStart']=counts.copy()
 # Finish the December 19 interrupted batch through the normal build and live verifier.
 interrupted = {
  'we-love-acreage-2026-12-15-91e7cfca89', 'we-love-beach-properties-2026-12-10-e74eb9c699',
  'we-love-penthouses-2026-12-09-e08cde2400', 'we-love-acreage-2026-12-11-5976aaea9d',
  'we-love-beach-properties-2026-12-10-25536619cd',
 }
 for article in state['articles']:
  slug = article['slug']
  if slug not in interrupted or (root/'public/journal'/slug/'index.html').exists():
   continue
  source = article['source']
  if slug == 'we-love-acreage-2026-12-15-91e7cfca89':
   record = record_for(source, load_reviewed(root))
   citations = record['supportingSources']
   if source.get('supportingSources') == [entry['url'] for entry in citations]:
    source['supportingSources'] = citations
  validate(article)
  report['articles'].append(dict(slug=slug, title=article['title'], collection=article['collection'],
                                 publishedAt=article['publishedAt'], sourceUrl=source['url'],
                                 propertyId=source['propertyId'], url=cfg['origin']+'/journal/'+slug+'/'))
 # Enforce the slot on recovery and manual runs too.
 if cfg.get('minimumReleaseDays') and state['articles']:
  from zoneinfo import ZoneInfo
  zone=ZoneInfo(cfg['timezone'])
  last=max(datetime.fromisoformat(a['publishedAt'].replace('Z','+00:00')).astimezone(zone).date() for a in state['articles'])
  if (now.astimezone(zone).date()-last).days<cfg['minimumReleaseDays']:
   cfg['maxArticlesPerRun']=cfg['maxReviewedArticlesPerRun']=0
 # Repair reviewed archive imagery inside the existing sole writer, independently of new-story eligibility.
 archive_records=load_reviewed(root);archive_queue=state.setdefault('archiveMediaRepairQueue',{});archive_policy=cfg.get('retryPolicy',{});archive_attempted=0
 for a in state['articles']:
  record=archive_records.get(a['source']['url'])
  if not record or not record.get('archiveMediaRepair'):continue
  current_image=a.get('sourceImage') or {}
  expected_image=record.get('replaceImageSha256')
  if expected_image:
   if expected_image!=current_image.get('imageSha256'):continue
  elif current_image.get('width')==1600 and current_image.get('height')==900:continue
  tracker=archive_queue.setdefault(a['slug'],{});revision=hashlib.sha256(json.dumps(record,sort_keys=True).encode()).hexdigest();changed=tracker.get('revision')!=revision
  cooling=bool(tracker.get('lastAttemptAt') and now-datetime.fromisoformat(tracker['lastAttemptAt'])<timedelta(hours=archive_policy.get('cooldownHours',6)))
  if not changed and (tracker.get('attempts',0)>=archive_policy.get('maxAttempts',5) or cooling):
   report.setdefault('publicationBlocks',[]).append({'sourceUrl':a['source']['url'],'title':a['title'],'reason':'Archive media repair held: '+tracker.get('lastError','bounded retry'),'retryStatus':'archive-retry-held'});continue
  if archive_attempted>=archive_policy.get('maxCandidatesPerRun',4):continue
  archive_attempted+=1;tracker.update(revision=revision,attempts=tracker.get('attempts',0)+1,lastAttemptAt=now.isoformat())
  try:
   reviewed=record_for({'url':a['source']['url'],'summaryHash':a['source']['summaryHash']},archive_records);media=reviewed_media(a['source'],root,reviewed)
   require_photo(media)
   tracker.update(status='verified',lastError=None)
   a.update(image=media['imageUrl'],imageAlt=media['sourceImageAlt'],imageCredit=media['credit'],sourceImage=media)
   for citation in reviewed.get('supportingSources',[]):
    supporting=a['source'].setdefault('supportingSources',[])
    if citation not in supporting:supporting.append(citation)
   report.setdefault('mediaRepairs',[]).append({'slug':a['slug'],'image':a['image'],'publishedAt':a['publishedAt'],'sourceUrl':a['source']['url'],'originalImageUrl':media['originalImageUrl'],'nativeWidth':media['originalWidth'],'nativeHeight':media['originalHeight']})
  except Exception as e:
   tracker.update(status='retry',lastError=str(e));report.setdefault('publicationBlocks',[]).append({'sourceUrl':a['source']['url'],'title':a['title'],'reason':'Archive media repair: '+str(e)})


 completed={a['slug'] for run in state['runs'] if run.get('productionVerified') for a in run.get('articles',[])}
 for a in state['articles']:
  if a['slug'] in completed:continue
  try:
   require_photo(a.get('sourceImage'))
   if not (root/'public'/a['image'].lstrip('/')).exists():
    original={'url':a['source']['url'],'summaryHash':a['source']['summaryHash'],'propertyId':a['source'].get('propertyId')}
    reviewed=record_for(original,load_reviewed(root))
    if not reviewed:raise MediaUnavailable('Pending publication photo missing; restore exact source asset')
    media=reviewed_media(original,root,reviewed)
    if media['imageSha256']!=a['sourceImage']['imageSha256']:raise MediaUnavailable('Pending reviewed photo changed')
   report['articles'].append({'slug':a['slug'],'title':a['title'],'collection':a['collection'],'url':cfg['origin']+'/journal/'+a['slug']+'/','publishedAt':a['publishedAt'],'sourceUrl':a['source']['url'],'propertyId':a['source'].get('propertyId'),'retryOfPendingPublication':True})
  except Exception as e:
   report.setdefault('publicationBlocks',[]).append({'sourceUrl':a['source']['url'],'propertyId':a['source'].get('propertyId'),'collection':a['collection'],'title':a['title'],'reason':str(e)})
 for source in cfg['sources']:
  try:
   data=fetch(source['url']);items,errors=parse_feed(data,source,now);source_result={'id':source['id'],'url':source['url'],'status':'ok','fetchedAt':now.isoformat(),'items':len(items),'parseRejected':len(errors),'discoveryOnly':bool(source.get('discoveryOnly')),'dispositions':{},'errors':errors,'finalUrl':FETCHED_URLS.get(source['url'],source['url'])};report['sources'].append(source_result)
   for error in errors:state['quarantine'].append({'at':now.isoformat(),'sourceId':source['id'],**error});report['quarantined']+=1
   for item in items:
    if now.date()-datetime.fromisoformat(item['sourceDate']).date()>timedelta(days=cfg['lookbackDays']):
     source_result['dispositions']['outside-lookback']=source_result['dispositions'].get('outside-lookback',0)+1;continue
    if source.get('discoveryOnly'):
     source_result['dispositions']['discovery-original-link-required']=source_result['dispositions'].get('discovery-original-link-required',0)+1
     existing=next((d for d in state['discovery'] if d['discoveryUrl']==item['url']),None)
     if existing:existing['lastSeenAt']=now.isoformat();report['duplicates']+=1
     else:state['discovery'].append({'at':now.isoformat(),'lastSeenAt':now.isoformat(),'sourceId':source['id'],'title':item['title'],'discoveryUrl':item['url'],'sourceDate':item['sourceDate'],'status':'original-publisher-link-required; not auto-published from Google redirect'});report['discovered']+=1
     continue
    if source_key(item) in urls or item['summaryHash'] in hashes:
     report['duplicates']+=1;source_result['dispositions']['already-published']=source_result['dispositions'].get('already-published',0)+1;continue
    item['collection']=category(item);item['priority']=source['priority']
    disposition='candidate-admitted' if item['collection'] else 'not-individual-property';source_result['dispositions'][disposition]=source_result['dispositions'].get(disposition,0)+1
    if item['collection']:candidates.append(item)
  except Exception as e:report['sources'].append({'id':source['id'],'url':source['url'],'status':'error','fetchedAt':now.isoformat(),'error':str(e)})
 def normalized(title):return re.sub(r'[^a-z0-9]+','',re.sub(r' - [^-]+$','',title).lower())
 for discovery in state['discovery']:
  match=next((c for c in candidates if normalized(c['title'])==normalized(discovery['title'])),None)
  if match:discovery.update(status='matched-validated-original-publisher-feed',originalUrl=match['url'])
 records=load_reviewed(root);manual,manual_blocks=manual_candidates(root,cfg,now)
 report['reviewedCandidateIntake']=len(manual)
 for block in manual_blocks:report.setdefault('publicationBlocks',[]).append(block)
 for item in manual:
  if source_key(item) in urls or item['summaryHash'] in hashes:report['duplicates']+=1;continue
  candidates=[x for x in candidates if source_key(x)!=source_key(item)];candidates.append(item)
 queue=state.setdefault('candidateQueue',{});report['newCandidatesDiscovered']=sum(source_key(i) not in queue for i in candidates)
 for item in candidates:
  old=queue.get(source_key(item),{})
  if old and old.get('item',{}).get('summaryHash')!=item['summaryHash']:
   old.setdefault('priorSourceVersions',[]).append({'summaryHash':old['item'].get('summaryHash'),'failedAttempts':old.get('attempts',0),'lastAttemptAt':old.get('lastAttemptAt'),'lastError':old.get('lastError')});old['priorSourceVersions']=old['priorSourceVersions'][-20:]
  queue[source_key(item)]={**old,'item':item,'discoveredAt':old.get('discoveredAt',now.isoformat()),'status':'pending'}
 manual_valid_ids={source_key(x) for x in manual}
 for url,row in queue.items():
  i=row['item']
  if source_key(i) in urls:row['status']='stored-awaiting-verification';continue
  if i.get('intake')!='reviewed-original-property-source' and category(i) is None:
   row['status']='not-individual-property';decision(report,i,row,'not-individual-property','Cached art/news item is outside the individual-property feature scope');continue
  if i.get('intake')=='reviewed-original-property-source' and source_key(i) not in manual_valid_ids:row.update(status='retry',lastError='Reviewed source no longer eligible; source validation failed or record removed');continue
  if now.date()-datetime.fromisoformat(i['sourceDate']).date()>timedelta(days=cfg['lookbackDays']):row['status']='expired';continue
  if not any(source_key(x)==source_key(i) for x in candidates):candidates.append(i)
 sp.write_text(json.dumps(state,indent=2)+'\n')
 retry=cfg.get('retryPolicy',{});attempted=0
 prepared_only=os.environ.get('LOL_PREPARED_ONLY')=='1'
 if prepared_only or os.environ.get('LOL_REVIEWED_ONLY')=='1':
  report['writerMode']='reviewed-only'
  reason='Writer API unavailable. Only validated prewritten features can proceed.'
  if prepared_only:
   reason='Only prepared features are enabled. Writer API disabled.'
   report['writerAccess']='disabled-by-policy'
  else:report.setdefault('publicationBlocks',[]).append({'title':'Writer access','reason':reason,'sourceUrl':None})
  ready=[]
  for candidate in candidates:
   if prepared_copy(candidate,records,manual_valid_ids):ready.append(candidate)
   else:decision(report,candidate,queue[source_key(candidate)],'deferred-writer-access',reason)
  candidates=ready
 for collection,item in fair_candidates(candidates,queue,state,cfg['collectionPriority'],source_key):
  row=queue[source_key(item)]
  if counts and counts[collection]>=cfg['publicationCadence']['perCollectionDaily']:
   row['status']='queued-next-cycle';decision(report,item,row,'deferred-article-limit','Section has filled its daily slots');continue
  record=records.get(item['url'],{})
  if record.get('summaryHash')==item['summaryHash'] and record.get('reviewRequired'):
   reason=record['holdReason'];row.update(status='review-required',lastError=reason);decision(report,item,row,'review-required',reason)
   report.setdefault('publicationBlocks',[]).append({'sourceUrl':item['url'],'title':item['title'],'collection':collection,'reason':reason,'retryStatus':'review-required','nextAttemptAt':None});continue
  identity_record=records.get(item['url'],{})
  if identity_record.get('summaryHash')==item['summaryHash'] and any(a['source'].get('propertyId')==identity_record.get('alreadyFeaturedPropertyId') and a['slug']==identity_record.get('duplicateOfArticleSlug') for a in state['articles'] if identity_record.get('alreadyFeaturedPropertyId')):
   row['status']='already-featured-property';row['duplicateOfArticleSlug']=identity_record['duplicateOfArticleSlug'];report['duplicates']+=1;decision(report,item,row,'duplicate-property','Exact property already featured: '+identity_record['duplicateOfArticleSlug']);continue

  media_revision,media_changed=reviewed_media_retry(item,records,row)
  type_gate_correction=item.get('sourceId')=='countrylife-property' and row.get('lastError')=='Not a supported individual property story' and category(item) is not None and not row.get('typeGateCorrectionApplied')
  exhausted=row.get('attempts',0)>=retry.get('maxAttempts',5)
  cooling=bool(row.get('lastAttemptAt') and now-datetime.fromisoformat(row['lastAttemptAt'])<timedelta(hours=retry.get('cooldownHours',6)))
  evidence_gate_correction=item.get('sourceId')=='countrylife-property' and row.get('lastError')=='Source-specific original writer required: LOL_SOURCE_BODY_TITLE_MISMATCH' and not row.get('evidenceGateCorrectionApplied')
  claim_gate_correction=item['url']=='https://www.countrylife.co.uk/property/a-wonderfully-romantic-conversion-on-a-spot-thats-been-a-mill-for-1-000-years' and row.get('lastError')=='Source-specific original writer required: LOL_UNSUPPORTED_PROPERTY_CLAIM' and not row.get('claimSupportCorrectionApplied')
  # Temporary single-pass trial. Leave counters and queue state intact for normal recovery.
  trial_end=datetime(2026,12,15,15,40,tzinfo=UTC)
  if (datetime(2026,12,15,3,40,tzinfo=UTC)<=now<trial_end and row.get('attempts',0)>0
      and not (media_changed or type_gate_correction or evidence_gate_correction or claim_gate_correction)):
   decision(report,item,row,'deferred-attempt-budget','Single-pass trial: unchanged candidate already attempted',trial_end.isoformat())
   continue
  if (exhausted or cooling) and not claim_gate_correction and not evidence_gate_correction and not media_changed and not type_gate_correction:
   row['status']='quarantined-retry-exhausted' if exhausted else 'retry-cooldown'
   next_at=(datetime.fromisoformat(row['lastAttemptAt'])+timedelta(hours=retry.get('cooldownHours',6))).isoformat() if not exhausted and row.get('lastAttemptAt') else None
   decision(report,item,row,row['status'],row.get('lastError','Retry held'),next_at)
   report.setdefault('publicationBlocks',[]).append({'sourceUrl':item['url'],'propertyId':item.get('propertyId'),'collection':collection,'title':item['title'],'reason':row.get('lastError','Retry held'),'retryStatus':row['status'],'nextAttemptAt':next_at})
   continue
  if len(report['articles'])>=cfg.get('maxReviewedArticlesPerRun',cfg['maxArticlesPerRun']) or (source_key(item) not in manual_valid_ids and len(report['articles'])>=cfg['maxArticlesPerRun']):
   row['status']='queued-next-cycle';decision(report,item,row,'deferred-article-limit','Per-run article limit; independent queued item remains eligible',now.isoformat());continue
  if attempted>=retry.get('maxCandidatesPerRun',12):
   row['status']='queued-next-cycle';decision(report,item,row,'deferred-attempt-budget','Bounded run budget; durable rotation resumes another item next cycle',now.isoformat());continue
  if type_gate_correction:row['typeGateCorrectionApplied']=True
  if evidence_gate_correction:row['evidenceGateCorrectionApplied']=True
  if claim_gate_correction:row['claimSupportCorrectionApplied']=True
  attempted+=1;row['checks']=row.get('checks',0)+1;state.setdefault('collectionLastAttemptAt',{})[collection]=now.isoformat()
  if media_revision:row['reviewedMediaRevision']=media_revision
  try:
   reviewed=record_for(item,records)
   sourceImage=reviewed_media(item,root,reviewed) if reviewed else resolve_media(item['url'],root,publisher=item['publisher'])
   require_photo(sourceImage)
   photos=listing_gallery(sourceImage,root,reviewed=reviewed)
   if not photos:raise MediaUnavailable('Additional matching listing photographs required. Hold for gallery review.')
   a=feature(item,collection,now,cfg,sourceImage,reviewed)
   a['gallery']=photos
   validate(a)
   if counts:counts[collection]+=1
   state['articles'].append(a);urls.add(source_key(item));hashes.add(item['summaryHash']);report['articles'].append({'slug':a['slug'],'title':a['title'],'collection':collection,'url':cfg['origin']+'/journal/'+a['slug']+'/','publishedAt':a['publishedAt'],'sourceUrl':item['url'],'propertyId':item.get('propertyId')});queue[source_key(item)].update(status='stored-awaiting-verification',lastAttemptAt=now.isoformat(),lastError=None);decision(report,item,row,'stored-awaiting-verification','New feature awaits actual deployment and live verification');sp.write_text(json.dumps(state,indent=2)+'\n')
  except Exception as e:
   queue[source_key(item)].update(status='retry',lastAttemptAt=now.isoformat(),attempts=queue[source_key(item)].get('attempts',0)+1,lastError=str(e));sp.write_text(json.dumps(state,indent=2)+'\n')
   next_at=(now+timedelta(hours=retry.get('cooldownHours',6))).isoformat() if row.get('attempts',0)<retry.get('maxAttempts',5) else None
   decision(report,item,row,'attempt-failed',str(e),next_at)
   state['quarantine'].append({'at':now.isoformat(),'url':item['url'],'reason':str(e)});report['quarantined']+=1;report.setdefault('publicationBlocks',[]).append({'sourceUrl':item['url'],'title':item['title'],'propertyId':item.get('propertyId'),'collection':item.get('collection'),'reason':str(e)})
 report['collections']=[{'name':c,'eligible':len([x for x in candidates if x['collection']==c]),'newFeatures':len([x for x in report['articles'] if x['collection']==c]),'status':'built-for-publication' if any(x['collection']==c for x in report['articles']) else 'blocked-eligible-property' if any(x.get('collection')==c or (x.get('sourceUrl'),x.get('propertyId')) in [(i['url'],i.get('propertyId')) for i in candidates if i['collection']==c] for x in report.get('publicationBlocks',[])) else 'queued-next-cycle' if any(i['collection']==c for i in candidates) else 'no-fresh-eligible-items'} for c in cfg['collections']];report['status']='built-for-publication' if report['articles'] else 'built-for-media-repair' if report.get('mediaRepairs') else 'no-eligible-content' if report.get('publicationBlocks') else 'nothing-new' if any(s['status']=='ok' and not next(x for x in cfg['sources'] if x['id']==s['id']).get('discoveryOnly') for s in report['sources']) else 'all-property-sources-failed';report['finishedAt']=datetime.now(UTC).isoformat()
 if not report['articles'] and not report.get('mediaRepairs') and not any(src['status']=='ok' and not next(x for x in cfg['sources'] if x['id']==src['id']).get('discoveryOnly') for src in report['sources']):report['status']='all-property-sources-failed'
 report['queueProgress']=progress(report,candidates);state['runs'].append(report)
 public=root/'public';(public/'images/journal').mkdir(parents=True,exist_ok=True)
 for a in state['articles']:
  path=public/'journal'/a['slug'];path.mkdir(parents=True,exist_ok=True);(path/'index.html').write_text(render(a,cfg['origin']))
 # Preserve all existing journal entries; replace only our explicitly delimited projection.
 index=public/'journal/index.html';body=index.read_text();body=re.sub(r'<!-- RSS_FEATURES_START -->[\s\S]*?<!-- RSS_FEATURES_END -->','',body);cards='<!-- RSS_FEATURES_START -->'+''.join(f'<article><p class="lol-mag-kicker">WE LOVE THIS LISTING / {E(desk_label(a))}</p><a href="/journal/{a["slug"]}/"><img src="{a["image"]}" alt="{E(a["imageAlt"])}" width="1600" height="900"><h2>{E(a["title"])}</h2></a>{ILLUSTRATION_DISCLOSURE_HTML if a.get("sourceImage",{}).get("isIllustration") else ""}<p>{E(a["deck"])}</p><time datetime="{a["publishedAt"]}">{a["publishedAt"][:10]}</time></article>' for a in reversed(state['articles']))+'<!-- RSS_FEATURES_END -->';body=body.replace('<h1>The journal.</h1>','<h1>The journal.</h1>'+cards);
 if state['articles']:
  latest=max(a['publishedAt'] for a in state['articles']);body=re.sub(r'Latest article: <time datetime="[^"]+">[^<]+</time>', 'Latest article: <time datetime="'+latest+'">'+latest[:10]+'</time>',body,count=1)
 index.write_text(body)
 feed_items=[];manifest=[]
 # Retain independently edited journal entries when the automated feed is rebuilt.
 curated_file=root/'operations/curated-journal.json'
 curated=json.loads(curated_file.read_text()) if curated_file.exists() else []
 known_slugs={a['slug'] for a in state['articles']}
 editions=list(reversed(state['articles']))+[a for a in curated if a['slug'] not in known_slugs and (public/'journal'/a['slug']/'index.html').is_file()]
 for a in sorted(editions,key=lambda row:datetime.fromisoformat(row['publishedAt']).timestamp(),reverse=True):
  url=cfg['origin']+'/journal/'+a['slug']+'/';feed_items.append('<item><title>'+E(a['title'])+'</title><link>'+url+'</link><guid>'+url+'</guid><pubDate>'+format_datetime(datetime.fromisoformat(a['publishedAt']))+'</pubDate><description>'+E(a['deck'])+'</description></item>');manifest.append({k:a[k] for k in ['slug','collection','title','deck','publishedAt','image','imageAlt','imageCredit']})
 (public/'journal/feed.xml').write_text('<?xml version="1.0"?><rss version="2.0"><channel><title>Love Our Listings · We Love This Listing</title><link>'+cfg['origin']+'/journal/</link><description>Independent attributed property features</description>'+''.join(feed_items)+'</channel></rss>');(public/'journal/published.json').write_text(json.dumps(manifest,indent=2)+'\n')
 sm=public/'sitemap.xml'
 if sm.exists():
  xml=sm.read_text()
  for a in state['articles']:
   url=cfg['origin']+'/journal/'+a['slug']+'/'
   if url not in xml:xml=xml.replace('</urlset>','<url><loc>'+url+'</loc></url></urlset>')
  sm.write_text(xml)
 latest_path=root/'src/data/latestPublished.ts';original=latest_path.read_text();old=json.loads(original.split('=',1)[1].strip().rstrip(';'));new=[]
 for a in reversed(state['articles']):new.append({'slug':a['slug'],'desk':'WE LOVE THIS LISTING / '+E(desk_label(a)),'title':a['title'],'deck':a['deck'],'image':a['image'],'date':a['publishedAt'][:10],'dateLabel':datetime.fromisoformat(a['publishedAt']).strftime('%B %d, %Y'),'imageAlt':a['imageAlt'],'imageCredit':a['imageCredit'],'videoEmbed':None})
 known={x['slug'] for x in new};new.extend(x for x in old if x['slug'] not in known);latest_path.write_text('export const latestPublished = '+json.dumps(new[:8],ensure_ascii=False)+';\n')
 registry_path=root/'operations/property-media.json';registry=json.loads(registry_path.read_text()) if registry_path.exists() else {'version':1,'articles':{}};registry['articles'].update({a['slug']:a['sourceImage'] for a in state['articles'] if a.get('sourceImage')});registry_path.write_text(json.dumps(registry,indent=2)+'\n');sp.write_text(json.dumps(state,indent=2)+'\n');(root/'operations/latest-run.json').write_text(json.dumps(report,indent=2)+'\n');write_status(root,state,report)
 if os.environ.get('GITHUB_OUTPUT'):
  with open(os.environ['GITHUB_OUTPUT'],'a') as f:f.write('has_articles='+str(bool(report['articles'])).lower()+'\n'+'has_media_repairs='+str(bool(report.get('mediaRepairs'))).lower()+'\n')
 print(json.dumps(report,indent=2))
 if report['status']=='all-property-sources-failed':raise RuntimeError('All direct property sources failed; Google discovery alone is not a publication')
 return report

def owner_notice(root,report):
 notice={'status':'pending-current-role-alert-proof','route':'existing-authorized-command-center-pull-reader','ownerReadVerified':False,'nextAction':'Verify exact current role incident and labeled canary in the existing Command Center reader; no new ingress or credentials required'}
 try:
  role=json.loads((root/'operations/four-roles.json').read_text())['roles']['watchdog'];delivery=role['ownerAlertDelivery'];age=(datetime.now(UTC)-datetime.fromisoformat(role['checkedAt'].replace('Z','+00:00'))).total_seconds()
  if delivery.get('verified') is True and role.get('sotLoad',{}).get('sha256')==report.get('sotLoad',{}).get('sha256') and 0<=age<=1800:
   notice.update(status='role-alert-delivery-last-verified',receiptUrl=delivery['receiptUrl'],eventId=delivery['expectedEventId'],verifiedAt=delivery['deliveredAt'],scope='Last independently verified role incident/canary delivery to intended reader; not owner read or every article notification')
 except (OSError,ValueError,KeyError,TypeError):pass
 return notice

def write_status(root,state,report):
 verified=next((r for r in reversed(state['runs']) if r.get('productionVerified')),None);status={'updatedAt':datetime.now(UTC).isoformat(),'runtime':'GitHub Actions cloud workflow','scheduleUTC':json.loads((root/'operations/site-sop.json').read_text()).get('scheduleUTC') if (root/'operations/site-sop.json').exists() else None,'sopVersion':report['sopVersion'],'sotLoad':report.get('sotLoad'),'automaticTriggerProof':report.get('automaticTriggerProof'),'publicationBlocks':report.get('publicationBlocks',[]),'health':'degraded' if report.get('publicationBlocks') or any(s['status']=='error' for s in report['sources']) else 'healthy','ownerNotification':owner_notice(root,report),'queueProgress':report.get('queueProgress'),'lastRunAt':report['startedAt'],'status':report['status'],'sources':[{'id':s['id'],'status':s['status'],'fetchedAt':s['fetchedAt'],'items':s.get('items',0)} for s in report['sources']],'collections':report.get('collections',[]),'googleDiscoveryItems':report['discovered'],'duplicatesFiltered':report['duplicates'],'quarantinedItems':report['quarantined'],'lastVerifiedFeatures':verified['articles'] if verified else [],'verifiedAt':verified.get('verifiedAt') if verified else None};(root/'public/publishing-status.json').write_text(json.dumps(status,indent=2)+'\n')
if __name__=='__main__':main()

"""Project actual independently verified publications into fresh public counters."""
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from reviewed_properties import source_key

ROOT = Path(__file__).resolve().parents[1]
cloud = '--cloud' in sys.argv
zone = ZoneInfo('America/Dawson_Creek')
day = datetime.now(zone).date().isoformat()
state = json.loads((ROOT / 'operations/publisher-state.json').read_text())
sop = json.loads((ROOT / 'operations/site-sop.json').read_text())
verified = {}
for run in state['runs']:
    if run.get('productionVerified') and run.get('verifiedAt'):
        for article in run.get('articles', []):
            verified[article['slug']] = {**article, 'verifiedAt': run['verifiedAt'], 'executionMode': run.get('executionMode', 'recorded-existing-publisher')}
# Include only independently verified curated pages with matching publication receipts.
curated_path = ROOT / 'operations/curated-journal.json'
if curated_path.exists():
    receipts = {e['url']: e for e in json.loads((ROOT / 'public/publication-results.json').read_text())['events']
                if e.get('status') == 'done' and e.get('verifiedAt') and e.get('url')}
    for entry in json.loads(curated_path.read_text()):
        event = receipts.get(entry['url'])
        if (event and event.get('publishedAt') == entry['publishedAt'] and event.get('title') == entry['title']
                and event['verifiedAt'] == entry.get('verifiedAt') and entry.get('sourceUrl')):
            verified.setdefault(entry['slug'], {**{k:entry[k] for k in ('slug','title','collection','url','publishedAt','sourceUrl','verifiedAt')},
                'propertyId':entry['slug'], 'executionMode':'operator-assisted-recovery'})
# A new journal URL can repeat an already verified source event. Keep its
# publication receipt, but credit only the first publication of each property
# on that source. Property IDs distinguish separate houses in one roundup.
sources = {article['slug']: article['source'] for article in state['articles']}
# Editorial review can identify the same listing event across different sources.
event_path = ROOT / 'operations/duplicate-publication-events.json'
repeat_events = json.loads(event_path.read_text()) if event_path.exists() else {}
hold_path = ROOT / 'operations/publication-media-holds.json'
media_holds = json.loads(hold_path.read_text()) if hold_path.exists() else {}
images = {a['slug']: (a.get('sourceImage') or {}).get('imageSha256') for a in state['articles']}
seen = set()
distinct = {}
for article in sorted(verified.values(), key=lambda a: datetime.fromisoformat(a['publishedAt'])):
    source = sources.get(article['slug']) or {'url': article.get('sourceUrl'), 'propertyId': article.get('propertyId')}
    hold = media_holds.get(article['slug'])
    if hold and source.get('url') == hold['sourceUrl'] and images.get(article['slug']) == hold['imageSha256']:
        continue
    identity = source_key(source) if source.get('url') else article['slug']
    repeat = repeat_events.get(article['slug'])
    if repeat and source.get('url') == repeat['sourceUrl']:
        original_slug = repeat['duplicateOfArticleSlug']
        if original_slug in distinct and sources.get(original_slug, {}).get('url') == repeat['originalSourceUrl']:
            seen.add(identity)
            continue
    if identity in seen:
        continue
    seen.add(identity)
    distinct[article['slug']] = article
today = sorted((a for a in distinct.values() if datetime.fromisoformat(a['publishedAt']).astimezone(zone).date().isoformat() == day), key=lambda a: datetime.fromisoformat(a['publishedAt']), reverse=True)
target = sop['publicationCadence']['dailyTargetMinimum']
section_target = sop['publicationCadence']['perCollectionDaily']
sections = {c: sum(a.get('collection') == c for a in today) for c in sop['collections']}
missing = {c: max(0,section_target-n) for c,n in sections.items()}
latest = max(distinct.values(), key=lambda a: datetime.fromisoformat(a['publishedAt'])) if distinct else None
proof = {'schemaVersion': 1, 'site': 'loveourlistings.com', 'date': day, 'timezone': zone.key,
         'dailyTargetMinimum': target, 'distinctNewLiveVerifiedPosts': len(today),
         'shortfall': sum(missing.values()), 'targetMet': not any(missing.values()),
         'bySection': sections, 'remainingBySection': missing, 'targetPerSection': section_target,
         'latestVerifiedAt': max((a['verifiedAt'] for a in distinct.values()), default=None),
         'latestPublishedAt': latest['publishedAt'] if latest else None,
         'articles': today, 'verificationScope': 'Actual public article text/date/source plus journal manifest, index, feed and sitemap; source dates remain separate from new publication dates.',
         'executionMode': 'existing-cloud-publisher' if cloud else 'operator-assisted-recovery',
         'unattendedExecutionVerifiedByThisRecovery': False}
# Only report closed days covered by the three-per-section rule. Use the same
# verified, deduplicated records as today, without carrying vacancies forward.
yesterday = (datetime.fromisoformat(day).date() - timedelta(days=1)).isoformat()
if yesterday >= '2026-12-18':
    prior = {c: 0 for c in sop['collections']}
    for article in distinct.values():
        c = article.get('collection')
        if c in prior and datetime.fromisoformat(article['publishedAt']).astimezone(zone).date().isoformat() == yesterday:
            prior[c] += 1
    shortfall = sum(max(0, section_target - n) for n in prior.values())
    proof['previousDay'] = {'date': yesterday, 'bySection': prior,
                            'shortfall': shortfall, 'targetMet': shortfall == 0}
(ROOT / 'public/daily-publication-proof.json').write_text(json.dumps(proof, indent=2) + '\n')
path = ROOT / 'public/publishing-status.json'
status = json.loads(path.read_text())
if not cloud:
    status['runtime'] = 'Operator-assisted recovery; unattended execution status is separate'
status['verifiedAt'] = proof['latestVerifiedAt']
status['lastVerifiedFeatures'] = today or ([latest] if latest else [])
status['dailyPublicationProgress'] = {k: proof[k] for k in ['date', 'timezone', 'bySection', 'remainingBySection', 'targetPerSection', 'dailyTargetMinimum', 'distinctNewLiveVerifiedPosts', 'shortfall', 'targetMet', 'latestVerifiedAt', 'latestPublishedAt']}
path.write_text(json.dumps(status, indent=2) + '\n')
events_path = ROOT / 'public/publication-results.json'
events = json.loads(events_path.read_text())
for event in events.get('events', []):
    if event.get('status') != 'failed':
        continue
    match = next((a for a in today if event.get('id', '').endswith(':' + a['slug'])), None)
    if match:
        event.update(resolvedAt=match['verifiedAt'], resolution='Subsequently published and independently verified', resolvedArticleUrl=match['url'])
events_path.write_text(json.dumps(events, indent=2) + '\n')
print(json.dumps({k: proof[k] for k in ['date', 'distinctNewLiveVerifiedPosts', 'dailyTargetMinimum', 'shortfall', 'latestVerifiedAt', 'latestPublishedAt']}))

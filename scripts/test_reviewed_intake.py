"""Keep requests available for genuinely new reviewed properties."""
import hashlib
import unittest
from datetime import datetime, timezone
from unittest.mock import patch
from reviewed_properties import manual_candidates, source_key

NOW=datetime(2026,12,19,18,tzinfo=timezone.utc)
CONFIG={'collections':['waterfront'],'lookbackDays':14}

def record(name, day=18):
    digest=hashlib.sha256(name.encode()).hexdigest()
    item={'url':'https://example.org/'+name,'summary':name,'summaryHash':digest,
          'feedPublishedAt':f'2026-12-{day:02d}T10:00:00Z'}
    return {'collection':'waterfront','item':item,'summaryHash':digest,
            'requiredSourceEvidence':['listing']}

class ReviewedIntakeTest(unittest.TestCase):
    def test_stored_source_or_summary_and_expired_entries_need_no_network(self):
        done,mirror,old,new=[record('done'),record('mirror'),record('expired',4),record('new',5)]
        entries={r['item']['url']:r for r in (done,mirror,old,new)}
        requests=[]
        def fetch(url):
            requests.append(url)
            return b'listing'
        counters={'alreadyStored':0,'expired':0}
        with patch('reviewed_properties.load',return_value=entries):
            valid,blocked=manual_candidates(None,CONFIG,NOW,fetch,
                stored_keys={source_key(done['item'])},stored_hashes={mirror['summaryHash']},intake_stats=counters)
        self.assertEqual(requests,[new['item']['url']])
        self.assertEqual(counters,{'alreadyStored':2,'expired':1})
        self.assertEqual([x['url'] for x in valid],requests)
        self.assertEqual(blocked,[])

    def test_live_source_checks_and_errors_are_retained(self):
        for result in (b'unrelated',ValueError('HTTP 429')):
            rec=record('unpublished')
            def fetch(url):
                if isinstance(result,Exception):
                    raise result
                return result
            with patch('reviewed_properties.load',return_value={rec['item']['url']:rec}):
                valid,blocked=manual_candidates(None,CONFIG,NOW,fetch,intake_stats={'alreadyStored':0,'expired':0})
            self.assertFalse(valid)
            self.assertEqual(len(blocked),1)
            self.assertIn('429' if isinstance(result,Exception) else 'facts changed',blocked[0]['reason'])

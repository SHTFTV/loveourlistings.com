"""End-to-end proof projections from synthetic publisher receipts, without network access."""
import json
import runpy
import shutil
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

SECTIONS = ('waterfront', 'mansions', 'penthouses', 'ranches', 'acreage', 'beach-properties')
SCRIPT = Path(__file__).with_name('refresh_manual_publication_proof.py')


def article(slug, stamp='2026-12-18T12:00:00Z', section='waterfront', source=None):
    return {'slug': slug, 'publishedAt': stamp, 'collection': section,
            'source': {'url': 'https://example.org/' + (source or slug)},
            'sourceImage': {'imageSha256': slug}}


def project(articles, day=19):
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, day, 12, tzinfo=tz)

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for folder in ('scripts', 'public', 'operations'):
            (root / folder).mkdir()
        script = shutil.copy(SCRIPT, root / 'scripts')
        runs = [{'productionVerified': True, 'verifiedAt': '2026-12-19T07:01:00Z', 'articles': articles},
                {'productionVerified': False, 'verifiedAt': '2026-12-18T14:00:00Z', 'articles': [article('pending')]}]
        files = {
            'operations/site-sop': {'collections': SECTIONS, 'publicationCadence': {
                'dailyTargetMinimum': 18, 'perCollectionDaily': 3}},
            'operations/publisher-state': {'articles': articles, 'runs': runs},
            'operations/publication-media-holds': {'held': {
                'sourceUrl': 'https://example.org/held', 'imageSha256': 'held'}},
            'public/publishing-status': {}, 'public/publication-results': {'events': []}
        }
        for path, data in files.items():
            (root / (path + '.json')).write_text(json.dumps(data))
        with patch('datetime.datetime', Clock), patch('builtins.print'):
            runpy.run_path(str(script))
        return json.loads((root / 'public/daily-publication-proof.json').read_text())


class ClosedDayTest(unittest.TestCase):
    def test_midnight_uses_dawson_creek_and_same_verification_filters(self):
        proof = project([article('old', '2026-12-18T06:59:59Z'), article('a', '2026-12-18T07:00:00Z'),
                         article('duplicate', source='a'), article('held'),
                         article('b', '2026-12-19T06:59:59Z'), article('today', '2026-12-19T07:00:00Z')])
        self.assertEqual(proof['previousDay'], {'date': '2026-12-18',
                         'bySection': {**dict.fromkeys(SECTIONS, 0), 'waterfront': 2},
                         'shortfall': 16, 'targetMet': False})
        self.assertEqual([a['slug'] for a in proof['articles']], ['today'])
        self.assertEqual(proof['shortfall'], 17)

    def test_oversupply_does_not_cover_another_section(self):
        full = [article(section + str(n), section=section) for section in SECTIONS for n in range(3)]
        self.assertTrue(project(full)['previousDay']['targetMet'])
        prior = project(full[:-1] + [article('extra')])['previousDay']
        self.assertEqual(prior['shortfall'], 1)
        self.assertFalse(prior['targetMet'])

    def test_no_retroactive_quota(self):
        self.assertNotIn('previousDay', project([], day=18))

"""A failed writer probe may only release prewritten, validated property copy."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

import worker_preflight
from publish_properties import prepared_copy
from reviewed_properties import source_key


class TestReviewedOnly(unittest.TestCase):
    def test_unauthorized_writer_keeps_repository_fence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ops = root / 'operations'
            ops.mkdir()
            (ops / 'site-sop.json').write_text('{"version":14}')
            env = root / 'env'
            flags = {'GITHUB_ENV':str(env), 'GITHUB_ACTIONS':'true', 'GITHUB_RUN_ID':'42'}
            error = HTTPError('https://api.openai.com/v1/responses', 401, 'Unauthorized', {}, None)
            origin = 'https://github.com/SHTFTV/loveourlistings.com'
            with patch.dict(os.environ, flags), patch('property_writer.response', side_effect=error), \
                    patch('subprocess.check_output', side_effect=['head', origin, 'head', 'head', 'head', 'changed']):
                receipt = worker_preflight.check(root)
                self.assertEqual(receipt['status'], 'reviewed-only')
                self.assertEqual(env.read_text().strip(), 'LOL_REVIEWED_ONLY=1')
                os.environ['LOL_REVIEWED_ONLY'] = '1'
                (ops / 'latest-run.json').write_text(json.dumps({'sotLoad':receipt['sotLoad'], 'writerMode':'reviewed-only'}))
                worker_preflight.fence(root)
                with self.assertRaisesRegex(RuntimeError, 'main advanced'):
                    worker_preflight.fence(root)

    def test_only_validated_complete_manuscripts(self):
        url = 'https://example.com/house'
        item = dict(url=url, summaryHash='abc', intake='reviewed-original-property-source')
        record = dict(summaryHash='abc', title='House', deck='Deck', paragraphs=[['Heading','Body']],
                      requiredSourceEvidence=['House'], media={'credit':'Agent'}, reviewedAt='2026-12-16',
                      reviewBasis='Source and images checked')
        valid = {source_key(item)}
        self.assertTrue(prepared_copy(item, {url:record}, valid))
        self.assertFalse(prepared_copy(item, {url:record}, set()))
        self.assertFalse(prepared_copy(dict(item, intake='rss'), {url:record}, valid))
        for change in (dict(summaryHash='changed'), dict(reviewRequired=True), dict(mediaOnly=True),
                       dict(paragraphs=[]), dict(requiredSourceEvidence=[]), dict(media=None)):
            self.assertFalse(prepared_copy(item, {url:{**record, **change}}, valid))

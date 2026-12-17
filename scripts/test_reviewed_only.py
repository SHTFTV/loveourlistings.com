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

class TestPreparedOnly(unittest.TestCase):
    def test_no_paid_probe_or_generation(self):
        import property_writer
        flags = {'GITHUB_ACTIONS':'true', 'LOL_PREPARED_ONLY':'1', 'LOL_REVIEWED_ONLY':'1',
                 'OPENAI_API_KEY':'synthetic-test-only', 'OPENAI_MODEL':'test'}
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, flags):
            root = Path(tmp)
            (root / 'operations').mkdir()
            (root / 'operations/site-sop.json').write_text('{"version":14}')
            origin = 'https://github.com/SHTFTV/loveourlistings.com'
            with patch('subprocess.check_output', side_effect=['head', origin]), patch('property_writer.response') as probe:
                receipt = worker_preflight.check(root)
                probe.assert_not_called()
                self.assertEqual(receipt['writerAccess'], 'disabled-by-policy')
            with patch('urllib.request.urlopen') as request:
                with self.assertRaisesRegex(RuntimeError, 'disabled'):
                    property_writer.response('test', {}, {})
                request.assert_not_called()

    def test_workflow_has_no_writer_credentials(self):
        workflow = (Path(__file__).resolve().parents[1] / '.github/workflows/property-publisher.yml').read_text()
        self.assertNotIn('OPENAI_', workflow)
        for flag in ['LOL_PREPARED_ONLY=1', 'LOL_REVIEWED_ONLY=1']:
            self.assertLess(workflow.index(flag), workflow.index('python3 scripts/worker_preflight.py'))

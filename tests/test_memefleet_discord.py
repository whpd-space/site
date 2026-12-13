import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit

from scripts.post_memefleet_discord import build_payload, main, post_report


class MemeFleetDiscordTests(unittest.TestCase):
    def test_latest_report_includes_stats_and_disables_mentions(self):
        fleet = {
            'date': '2026-12-06', 'participants_max': 12,
            'systems_protected': 4, 'arrests': 20, 'total_value': 1234567.89,
        }
        payload = build_payload({'fleets': [fleet, dict(fleet, date='2026-12-13')]})
        embed = payload['embeds'][0]
        self.assertIn('December 13, 2026', embed['description'])
        self.assertEqual([field['value'] for field in embed['fields'][:4]],
                         ['**12**', '**4**', '**20**', '**1,234,567.89 ISK**'])
        self.assertEqual(payload['allowed_mentions'], {'parse': []})

    def test_empty_history_has_no_message(self):
        self.assertIsNone(build_payload({'fleets': []}))

    def test_missing_secret_skips_reading_data_and_sending(self):
        with patch.dict('os.environ', {}, clear=True), \
             patch('scripts.post_memefleet_discord.Path.read_text') as read, \
             patch('scripts.post_memefleet_discord.urlopen') as send:
            main()
        read.assert_not_called()
        send.assert_not_called()

    def test_post_waits_for_confirmation_and_preserves_thread(self):
        payload = {'content': 'Results'}
        with patch('scripts.post_memefleet_discord.urlopen') as send:
            post_report('https://discord.com/api/webhooks/123/secret?thread_id=456&wait=false', payload)
        request = send.call_args.args[0]
        self.assertEqual(request.method, 'POST')
        self.assertEqual(json.loads(request.data), payload)
        self.assertEqual(parse_qs(urlsplit(request.full_url).query),
                         {'thread_id': ['456'], 'wait': ['true']})
        self.assertEqual(send.call_args.kwargs['timeout'], 30)

    def test_errors_do_not_expose_webhook(self):
        url = 'https://discord.com/api/webhooks/123/secret'
        for error, message in [
            (HTTPError(url, 429, url, {}, None), 'HTTP 429'),
            (URLError(url), 'network error'),
        ]:
            with self.subTest(error=error), \
                 patch('scripts.post_memefleet_discord.urlopen', side_effect=error):
                with self.assertRaises(RuntimeError) as raised:
                    post_report(url, {'content': 'Results'})
                self.assertIn(message, str(raised.exception))
                self.assertNotIn('secret', str(raised.exception))


if __name__ == '__main__':
    unittest.main()

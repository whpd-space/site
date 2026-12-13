#!/usr/bin/env python3
"""Post the latest recorded MemeFleet report to a Discord webhook."""

import json
import os
from datetime import date
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen


def build_payload(dataset):
    fleets = dataset.get('fleets', [])
    if not fleets:
        return None
    fleet = max(fleets, key=lambda row: row['date'])
    fleet_day = date.fromisoformat(fleet['date'])
    fleet_date = f'{fleet_day:%B} {fleet_day.day}, {fleet_day.year}'
    return {
        'allowed_mentions': {'parse': []},
        'embeds': [{
            'author': {'name': 'THE WORMHOLE POLICE'},
            'title': 'MemeFleet • Fleet Report',
            'url': 'https://whpd.space/MemeFleet.html',
            'color': 0x3498DB,
            'fields': [
                {'name': 'PvP Participants', 'value': f'**{fleet["participants_max"]:,}**', 'inline': True},
                {'name': 'Systems Protected', 'value': f'**{fleet["systems_protected"]:,}**', 'inline': True},
                {'name': 'Arrests', 'value': f'**{fleet["arrests"]:,}**', 'inline': True},
                {'name': 'Total Cases Value', 'value': f'**{fleet["total_value"]:,.2f} ISK**', 'inline': False},
                {'name': 'Explore the results', 'value': '[Fleet history](https://whpd.space/MemeFleet.html) • [Pilot leaderboards](https://whpd.space/MemeFleetLeaderboards.html)', 'inline': False},
            ],
            'description': f'**{fleet_date}**',
        }],
    }


def post_report(webhook_url, payload):
    # Ask Discord to confirm delivery, preserving options such as thread_id.
    parts = urlsplit(webhook_url)
    query = dict(parse_qsl(parts.query))
    query['wait'] = 'true'
    url = urlunsplit(parts._replace(query=urlencode(query)))
    request = Request(url, data=json.dumps(payload).encode('utf-8'), headers={
        'Content-Type': 'application/json',
        'User-Agent': 'WHPD-MemeFleet/1.0',
    }, method='POST')
    try:
        with urlopen(request, timeout=30) as response:
            response.read()
    except HTTPError as error:
        error.close()
        raise RuntimeError(f'Discord notification failed (HTTP {error.code}).') from None
    except (URLError, OSError):
        # Network error details can contain the secret webhook URL.
        raise RuntimeError('Discord notification failed due to a network error.') from None


def main():
    webhook_url = os.environ.get('DISCORD_WEBHOOK_URL', '').strip()
    if not webhook_url:
        print('::notice::DISCORD_WEBHOOK_URL is not configured; skipping Discord notification.')
        return
    dataset = json.loads(Path('data/memefleets.json').read_text(encoding='utf-8'))
    payload = build_payload(dataset)
    if payload is None:
        print('No recorded MemeFleet results; skipping Discord notification.')
        return
    post_report(webhook_url, payload)
    print('Posted latest MemeFleet results to Discord.')


if __name__ == '__main__':
    main()

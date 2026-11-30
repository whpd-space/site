#!/usr/bin/env python3
"""
Simple template builder for WHPD website.
Generates static pages from templates for GitHub Pages deployment.
Templates are in templates/, output goes to docs/ directory.
"""

import os
import re
import json
import html
import hashlib
from datetime import datetime
from pathlib import Path

from scripts.update_arrests import build_hotspot_rankings

# Define source and output directories
TEMPLATE_DIR = Path('templates')
OUTPUT_DIR = Path('docs')
ARRESTS_DATA_FILE = Path('data/arrests.json')
MEMEFLEETS_DATA_FILE = Path('data/memefleets.json')

# Template markers
TITLE_MARKER = '{{TITLE}}'
CONTENT_MARKER = '{{CONTENT}}'
PAGE_URL_MARKER = '{{PAGE_URL}}'
CSS_VERSION_MARKER = '{{CSS_VERSION}}'
JS_VERSION_MARKER = '{{JS_VERSION}}'
SITE_URL = 'https://whpd.space'

# Pages to build (filename, title)
PAGES = [
    ('index.html', 'The Wormhole Police'),
    ('Mission.html', 'The Wormhole Police - Mission'),
    ('AboutUs.html', 'The Wormhole Police - About Us'),
    ('ContactUs.html', 'The Wormhole Police - Contact Us'),
    ('LegalLibrary.html', 'The Wormhole Police - Legal Library'),
    ('Arrests.html', 'The Wormhole Police - Arrests'),
    ('MemeFleet.html', 'The Wormhole Police - MemeFleet'),
    ('MemeFleetLeaderboards.html', 'The Wormhole Police - MemeFleet Leaderboards'),
    ('MabelMotivation.html', 'The Wormhole Police - Mabel Motivation'),
    ('404.html', 'The Wormhole Police - 404'),
    ('legislation.html', 'The Wormhole Police - Legislation (Redirect)'),
    ('MarkeeDragonRedirect.html', 'The Wormhole Police - Markee Dragon Redirect'),
    ('HighsecBuybackRedirect.html', 'The Wormhole Police - Highsec Buyback Redirect'),
    ('LowsecBuybackRedirect.html', 'The Wormhole Police - Lowsec Buyback Redirect'),
    ('FreeSkillPointsRedirect.html', 'The Wormhole Police - Free Skill Points Redirect'),
]

STANDALONE_PAGES = [
    ('Hovercraft.html', 'mой ховеркрафт полон угрей!'),
]


def format_isk(value, decimal_places=2, include_unit=True):
    """Format an ISK amount for compact display."""
    value = float(value or 0)
    unit = ' ISK' if include_unit else ''
    for divisor, suffix in ((1_000_000_000_000, 't'), (1_000_000_000, 'b'), (1_000_000, 'm'), (1_000, 'k')):
        if value >= divisor:
            return f'{value / divisor:.{decimal_places}f}{suffix}{unit}'
    return f'{value:,.0f}{unit}'


def format_timestamp(value):
    """Format an ISO timestamp in a consistent UTC display."""
    timestamp = datetime.fromisoformat(value.replace('Z', '+00:00'))
    return f'{timestamp:%b} {timestamp.day}, {timestamp:%Y} at {timestamp:%H:%M} UTC'


def render_donuts_recipient(data_file=ARRESTS_DATA_FILE):
    """Render the current top-ranked personnel member for the Arrests hero."""
    with open(data_file, 'r', encoding='utf-8') as arrests_file:
        data = json.load(arrests_file)

    rankings = data.get('rankings', [])
    if not rankings:
        return '\n'.join([
            '<aside class="donuts-recipient" aria-labelledby="donuts-recipient-title">',
            '<span class="arrest-kicker">Top personnel</span>',
            '<h2 id="donuts-recipient-title">Today\'s Donuts Recipient</h2>',
            '<p class="donuts-recipient-empty">Awaiting the first personnel report.</p>',
            '</aside>',
        ])

    recipient = min(rankings, key=lambda officer: int(officer.get('placement') or 999_999))
    character_id = int(recipient['character_id'])
    name = html.escape(str(recipient['name']), quote=True)
    return '\n'.join([
        '<aside class="donuts-recipient" aria-labelledby="donuts-recipient-title">',
        '<span class="arrest-kicker">Top personnel</span>',
        '<h2 id="donuts-recipient-title">Today\'s Donuts Recipient</h2>',
        f'<a class="donuts-recipient-person" href="https://zkillboard.com/character/{character_id}/" target="_blank" rel="noopener noreferrer">',
        f'<img src="https://images.evetech.net/characters/{character_id}/portrait?size=128" width="72" height="72" alt="">',
        f'<span><strong>{name}</strong></span>',
        '</a>',
        '<div class="donuts-recipient-stats">',
        f'<span><strong>{int(recipient.get("arrests", 0)):,}</strong><small>Arrests</small></span>',
        f'<span><strong>{int(recipient.get("final_blows", 0)):,}</strong><small>Final blows</small></span>',
        '</div>',
        '</aside>',
    ])


def render_arrests_content(data_file=ARRESTS_DATA_FILE):
    """Render the generated arrest JSON into the Arrests page."""
    with open(data_file, 'r', encoding='utf-8') as arrests_file:
        data = json.load(arrests_file)

    escape = lambda value: html.escape(str(value), quote=True)
    summary = data.get('summary', {})
    systems_protected = summary.get('systems_protected')
    if systems_protected is None:
        protected_system_ids = {
            arrest.get('system_id')
            for arrest in data.get('arrests', [])
            if arrest.get('system_id')
        }
        systems_protected = len(protected_system_ids)
    rankings = [officer for officer in data.get('rankings', []) if int(officer.get('arrests', 0)) >= 5]
    dirtbags = data.get('dirtbags', [])[:10]
    hotspots = data.get('hotspots')
    if hotspots is None:
        hotspots = build_hotspot_rankings(data.get('arrests', []))
    hotspots = hotspots[:5]
    window = data.get('window', {})

    sections = ['<div class="arrests-meta">']
    if window.get('end') and data.get('generated_at'):
        sections.extend([
            '<span>Rolling seven days</span>',
            f'<span>Last refreshed {escape(format_timestamp(data["generated_at"]))}</span>',
        ])
    else:
        sections.append('<span>Awaiting the first GitHub Actions refresh</span>')

    sections.extend([
        '</div>',
        '<section class="arrest-summary" aria-labelledby="arrest-summary-title">',
        '<h2 id="arrest-summary-title">Weekly blotter</h2>',
        '<div class="arrest-stat-grid">',
        f'<div class="arrest-stat"><strong>{int(summary.get("arrests", 0)):,}</strong><span>Arrests</span></div>',
        f'<div class="arrest-stat"><strong>{int(summary.get("suspects", 0)):,}</strong><span>Suspects</span></div>',
        f'<div class="arrest-stat"><strong>{int(systems_protected):,}</strong><span>Systems protected</span></div>',
        f'<div class="arrest-stat"><strong>{escape(format_isk(summary.get("total_value", 0), decimal_places=1, include_unit=False))}</strong><span>Property seized</span></div>',
        '</div>',
        '</section>',
        '<section class="arrest-rankings" aria-labelledby="arrest-rankings-title">',
        '<div class="arrest-section-heading">',
        '<div><span class="arrest-kicker">Personnel standings</span><h2 id="arrest-rankings-title">Rankings</h2></div>',
        '<p>Ranked by arrest credits, then final blows and case value.</p>',
        '</div>',
        '<div class="arrest-table-wrap"><table>',
        '<thead><tr><th scope="col">Rank</th><th scope="col">Personnel</th><th class="arrest-number" scope="col">Arrests</th><th class="arrest-number" scope="col">Final blows</th><th class="arrest-number" scope="col">Case value</th></tr></thead>',
        '<tbody>',
    ])

    for officer in rankings:
        character_id = int(officer['character_id'])
        name = escape(officer['name'])
        placement = int(officer['placement'])
        sections.extend([
            '<tr>',
            f'<td class="arrest-placement" data-label="Rank">#{placement}</td>',
            '<th scope="row" data-label="Personnel">',
            f'<a class="arrest-personnel" href="https://zkillboard.com/character/{character_id}/" target="_blank" rel="noopener noreferrer">',
            f'<img src="https://images.evetech.net/characters/{character_id}/portrait?size=64" width="48" height="48" loading="lazy" alt="">',
            f'<span><strong>{name}</strong></span>',
            '</a>',
            '</th>',
            f'<td class="arrest-number" data-label="Arrests">{int(officer["arrests"]):,}</td>',
            f'<td class="arrest-number" data-label="Final blows">{int(officer["final_blows"]):,}</td>',
            f'<td class="arrest-number" data-label="Case value">{escape(format_isk(officer["case_value"]))}</td>',
            '</tr>',
        ])

    if not rankings:
        sections.append('<tr><td class="arrest-ranking-empty" colspan="5">No personnel met the weekly arrest quota.</td></tr>')

    sections.extend([
        '</tbody></table></div>',
        '<p class="arrest-quota-note">For those meeting or exceeding the quota of 5 arrests per week</p>',
        '</section>',
        '<section class="top-dirtbags" aria-labelledby="top-dirtbags-title">',
        '<div class="arrest-section-heading">',
        '<div><span class="arrest-kicker">Most wanted</span><h2 id="top-dirtbags-title">Top 10 Dirtbags</h2></div>',
        '<p>Ranked by arrests, then total case value.</p>',
        '</div>',
        '<div class="arrest-table-wrap"><table class="dirtbag-table">',
        '<thead><tr><th scope="col">Rank</th><th scope="col">Dirtbag</th><th class="arrest-number" scope="col">Arrests</th><th class="arrest-number" scope="col">Case value</th><th class="arrest-number public-record" scope="col">Public Record</th></tr></thead>',
        '<tbody>',
    ])

    for dirtbag in dirtbags:
        character_id = int(dirtbag['character_id'])
        loss = dirtbag['most_expensive_loss']
        killmail_id = int(loss['killmail_id'])
        sections.extend([
            '<tr>',
            f'<td class="arrest-placement" data-label="Rank">#{int(dirtbag["placement"])}</td>',
            '<th scope="row" data-label="Dirtbag">',
            f'<a class="arrest-personnel" href="https://zkillboard.com/character/{character_id}/" target="_blank" rel="noopener noreferrer">',
            f'<img src="https://images.evetech.net/characters/{character_id}/portrait?size=64" width="48" height="48" loading="lazy" alt="">',
            f'<span><strong>{escape(dirtbag["name"])}</strong><small>{escape(dirtbag["corporation_name"])}</small></span>',
            '</a>',
            '</th>',
            f'<td class="arrest-number" data-label="Arrests"><strong>{int(dirtbag["arrests"]):,}</strong></td>',
            f'<td class="arrest-number" data-label="Case value">{escape(format_isk(dirtbag["total_value"]))}</td>',
            '<td class="arrest-number public-record" data-label="Public Record">',
            f'<a class="dirtbag-loss" href="https://zkillboard.com/kill/{killmail_id}/" target="_blank" rel="noopener noreferrer">',
            f'<span>{escape(loss["ship_name"])}</span><strong>{escape(format_isk(loss["total_value"]))} ↗</strong>',
            '</a>',
            '</td>',
            '</tr>',
        ])

    if not dirtbags:
        sections.append('<tr><td class="arrest-ranking-empty" colspan="5">No dirtbags were arrested during this reporting period.</td></tr>')

    sections.extend([
        '</tbody></table></div>',
        '</section>',
        '<section class="dirtbag-hotspots" aria-labelledby="dirtbag-hotspots-title">',
        '<div class="arrest-section-heading">',
        '<div><span class="arrest-kicker">Enforcement map</span><h2 id="dirtbag-hotspots-title">Dirtbag Hotspots</h2></div>',
        '<p>Top 5 systems by arrests, then total case value.</p>',
        '</div>',
        '<div class="arrest-table-wrap"><table class="dirtbag-table hotspot-table">',
        '<thead><tr><th scope="col">Rank</th><th scope="col">System</th><th class="arrest-number" scope="col">Arrests</th><th class="arrest-number" scope="col">Case value</th><th class="arrest-number public-record" scope="col">Top killmail</th></tr></thead>',
        '<tbody>',
    ])

    for hotspot in hotspots:
        system_id = int(hotspot['system_id'])
        top_killmail = hotspot['top_killmail']
        killmail_id = int(top_killmail['killmail_id'])
        sections.extend([
            '<tr>',
            f'<td class="arrest-placement" data-label="Rank">#{int(hotspot["placement"])}</td>',
            '<th scope="row" data-label="System">',
            f'<a class="arrest-system" href="https://zkillboard.com/system/{system_id}/" target="_blank" rel="noopener noreferrer">{escape(hotspot["system_name"])} ↗</a>',
            '</th>',
            f'<td class="arrest-number" data-label="Arrests"><strong>{int(hotspot["arrests"]):,}</strong></td>',
            f'<td class="arrest-number" data-label="Case value">{escape(format_isk(hotspot["total_value"]))}</td>',
            '<td class="arrest-number public-record" data-label="Top killmail">',
            f'<a class="dirtbag-loss" href="https://zkillboard.com/kill/{killmail_id}/" target="_blank" rel="noopener noreferrer">',
            f'<span>{escape(top_killmail["victim_name"])} · {escape(top_killmail["ship_name"])}</span>',
            f'<strong>{escape(format_isk(top_killmail["total_value"]))} ↗</strong>',
            '</a>',
            '</td>',
            '</tr>',
        ])

    if not hotspots:
        sections.append('<tr><td class="arrest-ranking-empty" colspan="5">No protected systems were recorded during this reporting period.</td></tr>')

    sections.extend([
        '</tbody></table></div>',
        '</section>',
        '<p class="arrests-attribution">Killmail data: <a href="https://zkillboard.com/" target="_blank" rel="noopener noreferrer">zKillboard</a>. Names and universe metadata: EVE Online ESI.</p>',
    ])
    return '\n'.join(sections)


def render_memefleet_stats(data_file=MEMEFLEETS_DATA_FILE):
    """Render historical MemeFleet statistics from the generated JSON."""
    with open(data_file, 'r', encoding='utf-8') as stats_file:
        data = json.load(stats_file)

    escape = lambda value: html.escape(str(value), quote=True)
    fleets = data.get('fleets', [])
    sections = [
        '<section class="memefleet-history" aria-labelledby="memefleet-history-title">',
        '<div class="memefleet-history-heading">',
        '<div><span class="memefleet-kicker">Weekly reports</span><h2 id="memefleet-history-title">MemeFleet Statistics</h2></div>',
        '<p>Sunday enforcement activity from 1–3 PM Eastern.</p>',
        '</div>',
    ]

    if data.get('generated_at'):
        sections.append(
            f'<p class="memefleet-updated">Last refreshed {escape(format_timestamp(data["generated_at"]))}</p>'
        )
    else:
        sections.append('<p class="memefleet-updated">Awaiting the first GitHub Actions refresh</p>')

    if fleets:
        sections.extend([
            '<div class="memefleet-table-wrap"><table class="memefleet-table">',
            '<thead><tr><th scope="col">Date</th><th class="memefleet-number" scope="col">PvP Participants</th><th class="memefleet-number" scope="col">Systems Protected</th><th class="memefleet-number" scope="col">Arrests</th><th class="memefleet-number" scope="col">Total Cases Value</th></tr></thead>',
            '<tbody>',
        ])
        for fleet in fleets:
            fleet_date = datetime.fromisoformat(fleet['date'])
            date_label = f'{fleet_date:%B} {fleet_date.day}, {fleet_date:%Y}'
            sections.extend([
                '<tr>',
                '<th scope="row" data-label="Date">',
                f'<time datetime="{escape(fleet["date"])}">{escape(date_label)}</time>',
                f'<small>1–3 PM {escape(fleet["timezone"])}</small>',
                '</th>',
                f'<td class="memefleet-number" data-label="PvP Participants">{int(fleet["participants_max"]):,}</td>',
                f'<td class="memefleet-number" data-label="Systems Protected">{int(fleet["systems_protected"]):,}</td>' if 'systems_protected' in fleet else '<td class="memefleet-number" data-label="Systems Protected">N/A</td>',
                f'<td class="memefleet-number" data-label="Arrests">{int(fleet["arrests"]):,}</td>',
                f'<td class="memefleet-number" data-label="Total Cases Value">{escape(format_isk(fleet["total_value"]))}</td>',
                '</tr>',
            ])
        sections.extend([
            '</tbody></table></div>',
            '<p class="memefleet-note">PvP Participants is the maximum headcount on a single arrest during each fleet.</p>',
        ])
    else:
        sections.append('<div class="memefleet-empty">No completed fleet reports have been generated yet.</div>')

    sections.extend([
        '<p class="memefleet-attribution">Killmail data supplied by <a href="https://zkillboard.com/" target="_blank" rel="noopener noreferrer">zKillboard</a>.</p>',
        '</section>',
    ])
    return '\n'.join(sections)


def memefleet_rankings(fleets, names, year=None):
    """Count one attendance per fleet and rank each metric independently."""
    pilots = {}
    for fleet in fleets:
        if year is not None and fleet['date'][:4] != str(year):
            continue
        for pilot in fleet.get('pilots', []):
            character_id = int(pilot['character_id'])
            totals = pilots.setdefault(character_id, {
                'character_id': character_id,
                'name': names.get(str(character_id), f'Character {character_id}'),
                'attendance': 0, 'arrests': 0, 'final_blows': 0, 'pod_kills': 0,
            })
            totals['attendance'] += 1
            totals['arrests'] += pilot['arrests']
            totals['final_blows'] += pilot['final_blows']
            totals['pod_kills'] += pilot['pod_kills']
    rankings = {}
    for metric in ('attendance', 'arrests', 'final_blows', 'pod_kills'):
        rows = sorted((p for p in pilots.values() if p[metric] > 0),
                      key=lambda p: (-p[metric], p['name'].casefold(), p['character_id']))
        rank = 0
        previous = None
        ranked = []
        for index, pilot in enumerate(rows, 1):
            if pilot[metric] != previous:
                rank = index
            previous = pilot[metric]
            ranked.append({**pilot, 'rank': rank})
        rankings[metric] = ranked
    return rankings


def render_memefleet_leaderboards(data_file=MEMEFLEETS_DATA_FILE):
    with open(data_file, encoding='utf-8') as source:
        data = json.load(source)
    fleets = data.get('fleets', [])
    if not fleets or any(
        'pilots' not in fleet or any('arrests' not in pilot for pilot in fleet['pilots'])
        for fleet in fleets
    ):
        return '<p>Pilot rankings are awaiting the historical data refresh.</p>'
    escape = lambda value: html.escape(str(value), quote=True)
    periods = [('all', 'All time')] + [(year, year) for year in sorted(
        {fleet['date'][:4] for fleet in fleets}, reverse=True)]
    metrics = [('attendance', 'Attendance'), ('arrests', 'Arrests'), ('final_blows', 'Final blows'), ('pod_kills', 'Pod kills')]
    parts = ['<div id="leaderboard-controls" class="leaderboard-controls" hidden>',
             '<label for="leaderboard-period">Period</label><select id="leaderboard-period">']
    parts.extend(f'<option value="{key}">{label}</option>' for key, label in periods)
    parts.extend(['</select><label for="leaderboard-metric">Rank by</label><select id="leaderboard-metric">'])
    for key, label in metrics:
        selected = ' selected' if key == 'attendance' else ''
        parts.append(f'<option value="{key}"{selected}>{label}</option>')
    parts.extend(['</select></div>', '<p id="leaderboard-status" role="status"></p>',
                  f'<p class="memefleet-updated">Last refreshed {escape(format_timestamp(data["generated_at"]))}. '
                  f'Coverage: {escape(data["history_start"])} through {escape(fleets[0]["date"])}.</p>'])
    for period, label in periods:
        rankings = memefleet_rankings(fleets, data.get('pilot_names', {}), None if period == 'all' else period)
        for metric, title in metrics:
            rows = rankings[metric]
            parts.extend([f'<section class="leaderboard-panel" data-period="{period}" data-metric="{metric}" '
                          f'data-summary="{escape(label)}: {title}, {len(rows):,} pilots">',
                          f'<h2>{escape(label)}: {title}</h2>'])
            if rows:
                parts.extend(['<div class="memefleet-table-wrap"><table class="memefleet-table">',
                              f'<caption>{escape(label)}: {title}</caption>',
                              '<thead><tr><th scope="col">Rank</th><th scope="col">Pilot</th>',
                              f'<th scope="col" class="memefleet-number">{title}</th></tr></thead><tbody>'])
                for pilot in rows:
                    parts.append(f'<tr><td data-label="Rank">{pilot["rank"]}</td>'
                                 f'<th scope="row"><a href="https://zkillboard.com/character/{pilot["character_id"]}/">'
                                 f'{escape(pilot["name"])}</a></th>'
                                 f'<td class="memefleet-number" data-label="{title}">{pilot[metric]:,}</td></tr>')
                parts.append('</tbody></table></div>')
            else:
                parts.append('<p>No recorded activity for this ranking.</p>')
            parts.append('</section>')
    return '\n'.join(parts)


def get_content(filename):
    """Get content from .content.html file in templates directory."""
    content_file = TEMPLATE_DIR / filename.replace('.html', '.content.html')
    
    if not content_file.exists():
        print(f"Warning: Content file not found: {content_file}")
        return None
    
    with open(content_file, 'r', encoding='utf-8') as f:
        return f.read().strip()


def asset_version(path):
    """Return a short content hash for browser cache busting."""
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def build_page(template_path, output_path, title, content):
    """Build a page from template with given title and content."""
    with open(template_path, 'r', encoding='utf-8') as f:
        template = f.read()
    
    # Replace markers
    output = template.replace(TITLE_MARKER, title)
    output = output.replace(CONTENT_MARKER, content)
    page_url = f'{SITE_URL}/' if output_path.name == 'index.html' else f'{SITE_URL}/{output_path.name}'
    output = output.replace(PAGE_URL_MARKER, page_url)
    output = output.replace(CSS_VERSION_MARKER, asset_version(OUTPUT_DIR / 'css/style.css'))
    output = output.replace(JS_VERSION_MARKER, asset_version(OUTPUT_DIR / 'js/site.js'))
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(output)
    
    print(f"Built: {output_path}")


def main():
    """Build all pages from templates."""
    base_template = TEMPLATE_DIR / 'base.html'
    
    if not base_template.exists():
        print(f"Error: Template not found at {base_template}")
        return
    
    # Ensure output directory exists
    OUTPUT_DIR.mkdir(exist_ok=True)
    
    print("Building pages from templates for GitHub Pages...")
    print(f"Templates: {TEMPLATE_DIR.absolute()}")
    print(f"Output: {OUTPUT_DIR.absolute()}\n")
    
    built_count = 0
    for filename, title in PAGES:
        output_file = OUTPUT_DIR / filename
        
        # Get content from .content.html file
        content = get_content(filename)
        
        if content is None:
            print(f"Skipping: {filename}")
            continue

        if filename == 'Arrests.html':
            content = content.replace('{{DONUTS_RECIPIENT}}', render_donuts_recipient())
            content = content.replace('{{ARRESTS_CONTENT}}', render_arrests_content())
        if filename == 'MemeFleet.html':
            content = content.replace('{{MEMEFLEET_STATS}}', render_memefleet_stats())
        
        if filename == 'MemeFleetLeaderboards.html':
            content = content.replace('{{MEMEFLEET_LEADERBOARDS}}', render_memefleet_leaderboards())

        # Build the page
        build_page(base_template, output_file, title, content)
        built_count += 1
    
    for filename, title in STANDALONE_PAGES:
        build_page(TEMPLATE_DIR / filename, OUTPUT_DIR / filename, title, '')
        built_count += 1

    print(f"\n✓ Build complete! Generated {built_count} pages in docs/")
    print("Ready for GitHub Pages deployment from docs/ directory.")


if __name__ == '__main__':
    main()

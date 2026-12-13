# WHPD Website

Static website for The Wormhole Police Department, deployed via GitHub Pages.

## Quick Start

```bash
# Build all pages from templates
python3 build.py

# Test locally (serves from docs/)
python3 server.py

# Auto-rebuild on template changes
python3 watch.py
```

## Structure

```
whpd.space/
├── templates/
│   ├── base.html              # Layout with header/footer
│   └── *.content.html         # Page content (EDIT THESE)
├── docs/                      # Generated site (GitHub Pages)
│   ├── *.html                 # Built pages
│   ├── css/, images/, etc.    # Assets
└── build.py, watch.py         # Build tools
```

## Workflow

1. **Edit** templates in `templates/`
2. **Build** with `python3 build.py`
3. **Test** with `python3 server.py` (optional)
4. **Deploy** - commit and push to GitHub

## Arrests Data

`scripts/update_arrests.py` uses [zKillboard's APIs](https://zkillboard.com/api/docs/): alliance kills supply the seven-day W-space activity for WHPD (`99010102`), and character stats supply current membership. Only current members' WHPD kills count. ESI resolves names; `data/arrests.json` stores the report for `build.py`.

There is no local tracking roster. Membership follows zKillboard's cached character stats; failed requests preserve the previous report.

The **Update Arrests** workflow runs every day at 01:00 UTC, commits the refreshed arrest data to `main`, and republishes the Arrests page. To refresh it locally:

```bash
python3 scripts/update_arrests.py
python3 build.py
```

## MemeFleet Statistics

`scripts/update_memefleet_stats.py` retrieves historical W-space kills for The Wormhole Police alliance from July 2020 onward, then keeps kills from completed Sunday 1–3 PM `America/New_York` fleet windows. Each report includes the maximum participant count, unique systems protected, arrests, and total case value. Weeks with no recorded value are omitted. Once a history exists, normal updates fetch only the current and previous months and merge them into the stored dataset; pass `--full` to rebuild the entire history.

The **Update MemeFleet Stats** workflow runs Sundays at 23:00 UTC, at least three hours after the fleet ends in both standard and daylight time, commits the refreshed history to `main`, and republishes `MemeFleet.html`. It can also be run manually from GitHub Actions.

After a successful update and deployment, the workflow posts the latest recorded fleet's date, PvP participants, systems protected, arrests, and total case value to Discord, with links to the results and pilot leaderboards. Add the Discord webhook URL as a repository Actions secret named `DISCORD_WEBHOOK_URL` under **Settings → Secrets and variables → Actions**. The URL is passed only to the notification step and is never stored in the report. Missing secrets or empty history skip the notification; delivery failures fail the workflow after the site has been published. Every successful run, including manual reruns, posts the latest recorded report again; weeks omitted from the history leave the previous recorded fleet as the latest report.

`MemeFleetLeaderboards.html` ranks pilots by attendance, arrests, final blows, and pod-kill participation for each year and all time. Attendance counts a pilot once per fleet with an attacking killmail appearance. Arrests count each distinct killmail a pilot participated in, including capsule kills. Capsule kills count for every participating pilot; final blows count only the credited attacker. Both standard and Genolution capsules count. Rankings include public fleet participants regardless of alliance membership, and tied scores share a rank. The same Sunday fleet windows and non-zero-value fleet history used in the weekly reports define leaderboard coverage.

Schema version 4 stores per-fleet pilot counts and ESI names. Older datasets automatically trigger a full history backfill; subsequent refreshes replace only the current and previous months. The weekly workflow republishes both fleet pages.

```bash
python3 scripts/update_memefleet_stats.py
python3 build.py
```

## GitHub Pages Setup

**Repository Settings → Pages:**
- Source: Deploy from a branch
- Branch: `main`
- Folder: `/docs`

Your site will be at `https://USERNAME.github.io/REPO/`

## Making Changes

**Edit content:**
```bash
nano templates/Mission.content.html
python3 build.py
```

**Edit layout (header/footer):**
```bash
nano templates/base.html
python3 build.py  # Rebuilds all pages
```

**Add new page:**
1. Create `templates/newpage.content.html`
2. Add to `PAGES` list in `build.py`
3. Run `python3 build.py`

## License

© YC 127 WHPD | ALL RIGHTS RESERVED

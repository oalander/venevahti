# Venevahti — central snapshot mode

Website: https://oalander.github.io/venevahti/

The central database is `data.js` (window.YACHT_DATA), including individual advertisements, potential models, sources, and historical price observations. All devices load this same snapshot from GitHub Pages. No automatic collection, paid APIs, or email delivery. The Pages workflow validates and deploys on a push or manual dispatch; the old feed script is retained for reference but is no longer invoked.

## Manual updates

Use Search with ChatGPT or Check known listings to generate a request from current filters. Copy it into ChatGPT and ask the connected GitHub integration to update the central snapshot. The site does not send an API request. Update data.js directly, retaining IDs, all previous observations, price history, and separate physical boats. Keep source links and observation dates; do not mark a cached page freshly available. Never infer sale solely from a search omission or connection failure. If explicitly removed, move to History and use the last observed active date as an estimated sold date, not proof of sale. Unknown dates remain unknown.

The initial snapshot retains previously collected records, not a newly verified full inventory. The publication date is not a verification date. Default filters: €35,000–70,000, 35–40 ft, 1990 onward, Finland, Sweden, Denmark, Netherlands, Belgium. Target search scope: €15,000–150,000, 30–50 ft, all years.

## Data and privacy

GitHub Pages and the repository are public. The demo login is not real access control. Publish only data permitted for public reuse; do not copy marketplace inventory, descriptions, photos, or private seller information without permission. Legacy browser listing imports can be exported privately and are not merged into the central database. Personal favourites, notes, hidden boats, comparison, and source drafts remain browser-local. To add shared sources, update both sources.json and the sources array in data.js. No secret credentials are needed. Do not commit credentials or personal notes.

Deployment: Settings → Pages → GitHub Actions. The workflow "Publish Venevahti central snapshot" runs on push and manual dispatch, not hourly.

## 9 December 2026: inventory reset

Removed the previous 19 advertisement records from the current database; generic potential models retained. Seeded two distinct yachts from the recently indexed Schepenkring for-sale inventory. The indexed observations are approximate 3 December and live direct page checks were unavailable. Do not treat this as comprehensive or live availability. The previous database remains in Git commit history. No scheduled collection.

# Venevahti — curated yacht search dashboard

Website: https://oalander.github.io/venevahti/

Four sections: Search (native marketplace links), Added boats (shared curated list with comparison and removal), Potential models (indicative estimates), Sources & settings (shared marketplace management). Default discovery criteria are €35–70k, 35–40 ft, 1990 onward, five countries. Marketplace links do not automatically transfer the filters. In Sources & settings, Edit search link accepts a public, shareable filtered results URL from the destination, which opens unchanged. Saved searches are fixed presets, not dynamically rewritten. Copy criteria provides prices, feet, metres and years. No marketplace scraping or scheduled collection.

## Shared changes

Add boat, Remove boat, Add marketplace, Edit search link and Remove marketplace open a prefilled public GitHub issue. Sign in as oalander and submit the issue. The workflow accepts only owner-created requests with the exact recognized title and JSON command, validates inputs, tests the handler, commits data.js and sources.json, and deploys Pages. The issue is public; do not enter private details or credentials. Refresh the site after a successful run. If a change fails, check Actions. No browser token or paid backend. You may instead ask ChatGPT to update the repository directly. The old refresh scripts are not invoked.

Added boats are not guaranteed currently available. All retained boats have direct listing URLs; verify at source. Removed boats are no longer in the active shared list but remain in prior Git commits. Price observations remain in each retained boat. Generic models and existing source entries are preserved. Personal favourites, notes, photos, hidden flags and comparison remain browser-local. The repository and site are public; demo login is not access protection. Publish only permitted facts and links.

Search with ChatGPT and Research with ChatGPT create a copyable prompt; the user pastes it into ChatGPT, not an API call. Live availability must be checked before being claimed. Owner-approved issue workflow runs only on push, manual dispatch or an authorized change request; no timer.

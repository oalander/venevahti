# Venevahti v3 — Northern European sailing yachts

A static GitHub Pages application with optional hourly GitHub Actions feed collection and email alerts. Includes the original 19 individual advertisements (including historical/unverified records) and 33 potential models from the comparison workbook. The seed data are not a complete or currently verified market inventory.

## Deploy (free public repository)

1. Create a **public** GitHub repository named `venevahti` under account `oalander`, with default branch `main`. Extract this ZIP and upload all contents to the repository root, including the hidden `.github/workflows/` directory. When using the GitHub web UI, ensure the workflow file is included; alternatively use `git add .`, commit and push. No `node_modules` or build service is required.
2. In repository **Settings → Pages → Build and deployment**, select **GitHub Actions** as the source (not Deploy from a branch).
3. In **Settings → Actions → General**, allow the workflow to run and permit repository write access if your organization settings require it. The workflow requests `contents: write`, `pages: write`, `id-token: write`. A protected main branch that disallows bot commits must be configured accordingly.
4. Open **Actions → Hourly yacht refresh and Pages deployment → Run workflow** on `main`. The same workflow collects, saves data, and deploys a Pages artifact. After success, the Pages address is shown in Settings → Pages (typically `https://oalander.github.io/venevahti/`).
5. Login with username `ldjohnson` and password `magnum`. This is a demonstration gate, not security. Do not reuse this password elsewhere. The data and source code remain public. Notes and favourites stay in local browser storage; they are not synchronized and are not protected from other users of that browser.

The job is scheduled at minute 17 each hour (UTC), with a manual workflow dispatch option. GitHub schedules can be delayed or disabled after 60 days without repository activity, and a public repository is needed for the intended free setup. No marketplace requests are made for manual-only sources. The initial workflow can deploy the site without any feeds or email credentials. If there are no feeds, it reports that explicitly; it does not pretend to have refreshed listings.

## Owner configuration

- Repository: https://github.com/oalander/venevahti (expected; not created by this package).
- Website: https://oalander.github.io/venevahti/ (available after deployment).
- Edit `config.json` for the collection limits. The updater includes all build years in the collection; the UI defaults to 1990 onward. Retention is indefinite: there is no automatic deletion of listings or price observations. GitHub storage and platform limits still apply.
- Email alerts are disabled (`alerts.json`); no recipient was provided. Once SMTP secrets including `ALERT_TO` are configured, enable alerts for new matching listings only. No email credentials are stored in the repository.
- No new live inventory was collected for this configuration release. All listed marketplaces remain manual until compatible authorized feeds are connected.

## Defaults and features

- Price EUR 35,000–70,000, length 35–40 ft, build year 1990 onward, five selected countries. All limits are editable; empty limits are unrestricted. A larger search only shows more **collected** records, not an automatic query to external websites.
- Individual advertisements and potential models remain separate; target ranges overlap filters in the model view. Historical records can be shown by checkbox. All records of the same model remain separate unless the exact canonical ad URL or explicit shared `physicalBoatId` matches.
- Cards / sortable table, favourite and hidden filters, comparison of up to four boats, browser-local notes, CSV export, personal backup and restore, new indicator for first seen within seven days, VAT status and equipment ages.
- Price history begins with the imported price snapshot; no fabricated past prices. Subsequent authorized feed observations append only changes. First-seen date is unknown for imported ads; a NEW label is reserved for newly collected boats. An absent row is not proof of sale. Explicit status updates from a feed are retained. The source settings page shows errors and last run.
- Photo support: feed-supplied licensed HTTPS photo URLs or personal permitted URLs entered under boat details. The imported workbook contains no verified image URLs; cards link to actual listing galleries until a permitted photo is provided. Broken images display a placeholder. No stock or AI image is represented as a real listing photo.
- VAT is seller-reported or unknown; country of sale does not prove EU VAT payment.

## Add websites and feeds

The Sources & settings tab lists Nettivene, Blue Ocean, Båtagent Finland, Blocket, Båtagent Sweden, Knape Marin, Scanboat, YachtBroker, De Valk, HISWA, YachtFocus, Botentekoop, Yachtlink, Boat24 and YachtWorld, with country labels. These are manual search links unless explicitly connected to an authorized feed. No general marketplace scraping, bypass of access restrictions, or automatic login is included. Blocket and other sites may need permission or a partner feed; verify their terms and image rights. A regular URL is not a data feed.

1. Add a website using the form. To change an existing source, remove it and add it again. A source may be manual or include an authorized normalized JSON feed URL. Check permission only if you really have it. Never put secrets or signed/private URLs in the public configuration.
2. Click **Download sources.json**, replace `sources.json` at repository root and commit. Browser changes alone do not modify GitHub. On another browser or after restoring repository sources, the published source list will reflect the committed configuration.
3. The next hourly job or manual run fetches every authorized JSON feed. For sources with a different schema, create a permitted adapter to convert their data to the normalized format. This package does not include specific marketplace adapters or access agreements.

### Normalized feed format

An HTTPS endpoint returning a JSON array or `{"boats":[...]}`; `sample-feed.json` is an example fixture, not a live feed. Each row must identify type `sailboat` (or `sail` / `sailing yacht`), model, country, HTTPS listing URL. `price` is EUR and must be accompanied by `currency: "EUR"`; `loa`, beam, draft in metres; displacement in metric tonnes; ages derived from year fields. Numeric fields must be JSON numbers. Optional `physicalBoatId` must be a reliable, globally shared identifier for the exact physical boat (not model name or year). A feed may include all prices and lengths. New rows with known price outside €15,000–150,000 or known length outside 30–50 ft are skipped; unknown values are retained for review. Existing boats continue to receive updates even if their price or length moves outside the collection limits. No build-year limit is applied to collection. The UI and alerts have their own narrower default filters. The `photo` must be a permitted direct HTTPS image URL. `vatStatus`: `Paid (reported)`, `Not paid (reported)`, or `Unknown`. Unknown equipment years should be omitted, not assumed original. Additional seller text may be summarized in `notes`. Set status to `Sold`, `Under offer` or `Withdrawn` only when explicitly known. Feed sizes limited to 8 MB, timeout 30 seconds; errors retain existing rows. Identical models with different URL/IDs remain distinct. Cross-site duplicates without a reliable shared identifier are not automatically merged.

## Email alerts (optional)

The free site does not send email directly. The scheduled job supports a standard SMTP account you supply, e.g. a provider with a free allowance. Configure **Settings → Secrets and variables → Actions → New repository secret**:

| Secret | Meaning |
|---|---|
| `SMTP_HOST` | Your SMTP provider host |
| `SMTP_PORT` | 587 (STARTTLS, default) or 465 (TLS) |
| `SMTP_USER` | SMTP username |
| `SMTP_PASSWORD` | Provider-approved app password or SMTP credential |
| `ALERT_TO` | Recipient email address |
| `ALERT_FROM` | Optional approved sender; defaults to SMTP_USER |

Never commit credentials. In Sources & settings, enable alerts and choose independent price/length/year/country filters, then download `alerts.json` and commit it. The job sends one digest for newly discovered matching boats, not old imported ones or mere price changes. Failed emails are retained for retry. A crash or failed repository push after SMTP acceptance could cause a duplicate message on retry. Actual delivery depends on the provider and its free quota. SMTP credentials and recipient have not been configured or tested against a live provider.

## Test and local use

`python -m http.server 8000` and open `http://localhost:8000` (Web Crypto requires HTTPS or localhost). `node --check app.js` and `python scripts/test_refresh.py` validate the JavaScript syntax and test the refresh pipeline with mock feeds, duplicate identities, separate same-model boats, price changes, a mocked email sender and source failure. GitHub deployment and real SMTP/feed connectivity must be tested in your repository. `python scripts/refresh.py` runs the updater locally; it writes `data.js`, so use a copy when experimenting.

Repository files: `index.html`, `style.css`, `app.js`, `auth.js`, `data.js`, `sources.json`, `alerts.json`, `config.json`, `scripts/refresh.py`, `scripts/test_refresh.py`, `sample-feed.json`, `.github/workflows/refresh-and-deploy.yml`. GitHub Pages deployment publishes only the five frontend files. GitHub Actions persists history to the main branch and publishes the refreshed artifact in the same workflow.


## v4: Availability and History

Available boats requires an available state, direct HTTPS advertisement URL and last-seen date. History includes sold, removed, reserved and unverified records. An estimated sold date is the last active observation, not proof of sale. Unknown dates remain unknown. The updater migrates existing records without changing IDs. A listing that returns becomes available again without losing its price history. Multiple source observations are tracked independently. Only a successful complete inventory feed with source configuration `completeSnapshot: true` and response `{"complete":true,"boats":[...]}` can infer removal by absence; incremental arrays, partial snapshots and failures cannot. Enable this only for an authorized exhaustive feed covering a stable inventory scope. Explicit removed/sold statuses are also handled. No automatic marketplace feeds are currently connected.

The personal listing import in Sources & settings is browser-local. Import the separately supplied JSON; never upload it to the public repository. Manual observations require manual checking and may be marked removed; the last seen date is used as the estimated sold date. Import/export does not publish to GitHub or trigger scheduled emails. Nettivene terms restrict collection and republication, and its dealer integration is paid. See https://www.almamedia.fi/markkinapaikkaehdot/ and https://www.almamobility.fi/hinnastot/.

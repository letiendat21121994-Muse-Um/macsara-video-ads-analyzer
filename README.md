# Macsara Video Ads Analyzer · Local Studio

A persistent Windows workspace and Codex skill for **3 videos + 2 primary texts + 2 headlines**, in English. It integrates the earlier GitHub prototype with the local `skill-ads-creators` app. The old keyword scorer and canned sale/testimonial copy are replaced with saved, evidence-based analysis and explicit product uncertainty.

## Open the working app

Requires Python 3.10+ with Tkinter for the folder picker; the server itself uses the standard library. No Node build, account key or paid AI call is required.

1. Extract this repository ZIP into a folder on your computer.
2. Double-click **Open Studio.vbs** and select your creative folder.
3. The app opens on `127.0.0.1`. Leave the local helper running while you work.

Or run:

```powershell
python -X utf8 scripts/launch_studio.py --root "D:\Lên Ads"
```

`index.html` / GitHub Pages is only the startup guide; it cannot scan a local drive. A running app is typically at `http://127.0.0.1:8766/`. The launcher uses another available local port if necessary. It reuses a matching project instead of silently opening another folder.

## Analyze with Codex

This repository is also a skill bundle: install its contents in `~/.codex/skills/skill-ads-creators`, or keep using the updated existing installation. Then invoke `$skill-ads-creators D:\Lên Ads`. See [SKILL.md](SKILL.md) and [Vietnamese guide](HUONG_DAN.md).

The app inventories files and displays saved analysis. The **AI analysis** tab prepares prompts for **ChatGPT / Codex or Gemini App**, then previews/imports their JSON responses. Attach the requested clips yourself in the chosen app. There is no API key requirement, paid AI call or automatic video upload. Preparing a request does not run vision or speech recognition. Record actual observations, timestamps and limits; verify product candidates against official shop pages. Unknown color, length, SKU or price does not block a coherent draft group. Reuse unchanged media analysis by SHA-256. See [AI handoff](references/ai-analysis.md).

**Auto Group** previews trios by extension type, angle family and season from analyzed, ungrouped videos. Choose a Ring, review the proposal, then apply it to create real group folders. Existing groups are preserved. Duplicates, changed/unreadable clips and incompatible leftovers stay in the pool with reasons. Each trio is committed separately; if a later group fails, completed groups remain saved.

**Overview** lists groups and processed videos, separating analysis status, product confirmation and publication. Filter/search and export both lists as CSV; the reports ZIP includes these summaries. A scanned or unreadable video is not counted as processed.

For structured imports, see [content schema](references/content-schema.md):

```powershell
python -X utf8 scripts/flexible_app.py init --root "D:\Lên Ads"
python -X utf8 scripts/flexible_app.py export --root "D:\Lên Ads" --out "project.json"
python -X utf8 scripts/flexible_app.py import --root "D:\Lên Ads" --analysis "analysis.json"
python -X utf8 scripts/flexible_app.py serve --root "D:\Lên Ads"
```

The exported project snapshot and `analysis.json` are different formats; do not substitute one for the other.

## What is saved

- Real group folders under `Flexible Ads/<stable-id>/`, original paths for return, editable group names and five Rings.
- Draft/used/live status, publication date, Campaign and Adset; used/live cards collapse.
- Copy revisions, separate text/headline ratings, verdicts and reported metrics with scope and dates. A manual copy edit gets a new ID; old ratings remain attached to old wording.
- Per-video analysis TXT, per-group copy TXT, all reports ZIP, project metadata snapshot, search and saved product-match view. Export does not refresh analysis or prices.
- Project state: `<creative folder>/.ads-creators/project.json`. Shared ratings: `~/Documents/Codex/AdsCreators/feedback.sqlite3`. Keep both plus the media when backing up; a snapshot alone is not a complete portable backup.

Folders named **Đã lên Ads**, **Đã Upload** and `.ads-creators` are excluded before descent at every depth. Symlinks/junctions are skipped. Creating a group moves three videos into its real group folder. Ungrouping returns survivors without overwriting user files; a group below three dissolves.

## Ring rules and limits

1. First Hello — cold introduction / desired look.
2. Second Hello — cold audience / a different product or practical angle.
3. Third Hello — real testimonial, requiring quote, attribution, source and timestamp.
4. First Close — planned for viewers of Rings 1 + 2.
5. Second Close — planned for viewers of Rings 2 + 3.

Rings do not configure actual Meta audiences. The local generator selects rule-based copy patterns using verified common features and comparable ratings; it is not an LLM or model training. No fabricated reviews, automatic Black Friday discount, guarantee or product claims. Product matches remain candidates until verified; prices are last-checked values. Flexible Ads may mix texts/headlines independently, so group metrics do not identify a winning text/headline pair. No ad publishing or account changes are implemented.

## Upgrade from the static prototype

Keep your current files and `.ads-creators` data. Back them up before replacing code, then restart only this app's helper. Existing schema-2 IDs, groups, ratings and history are reused; do not re-import stale analysis over manual edits or used/live copy.

The startup page can download old `macsara-video-ads-v1` browser metadata when opened on the same origin and browser. It leaves that data unchanged. The previous version did not persist local video uploads; missing footage must be reselected from your own files. Legacy metadata does not prove product matches and is not automatically converted into file-moving groups.

## Checks

```powershell
python -X utf8 scripts/test_flexible_app.py
python -X utf8 scripts/test_analysis_workflow.py
```

The included GitHub Actions workflow runs these fixture-based checks with read-only repository access. It does not access user media or publish ads. For optional tools (FFmpeg, local transcripts, Gemini, Shopify CSV and Ads Manager exports), see [integration notes](references/github-integration.md). Automatic catalog/metrics CSV ingestion and a Gemini API adapter are not implemented in this edition.

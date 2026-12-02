# GitHub integration and tools

The source project is `https://github.com/letiendat21121994-Muse-Um/macsara-video-ads-analyzer`.
The integrated local edition uses the same `scripts/flexible_app.py`, `assets/flexible.*`, tests and skill rules. It replaces the original static keyword scorer and canned offer engine. Do not restore those heuristics as actual video understanding, a live product feed or measured creative performance.

## Resume or upgrade

- Run `python <skill>/scripts/launch_studio.py --root "<creative folder>"` to reuse/open the matching local server. On Windows launch a persistent helper hidden; do not start duplicate servers.
- Read `<root>/.ads-creators/server.json` if present and verify `/api/state` returns the requested root before reusing its URL. A registry is a hint, not proof a process is running.
- On an upgrade, copy/backup the existing skill and `project.json` first; update app code, then restart only the known app process. Do not overwrite project data with repository fixtures. Preserve IDs, history, manual edits, ratings, used/live state and group paths.
- Keep code changes in a local branch. Do not push, merge or publish without user authorization. Never add creative videos, `.ads-creators`, project snapshots, feedback SQLite, keys or private analyses to GitHub. A code-only ZIP and patch can be delivered if remote write is unavailable.
- GitHub Pages only serves the startup page. It cannot scan `D:\` or operate real group folders. Open the local server for the working app. The startup page can download the prior static app's browser data on the same origin; this preserves metadata only, not missing media or verified product evidence. Never clear that data on an upgrade.

## App improvements

The dashboard supports project search, evidence/improvement details, a product-match view, per-video TXT, per-group TXT, all reports ZIP and a project JSON snapshot. Exports use the saved analysis; they do not run vision, transcribe audio or refresh prices. The JSON snapshot excludes media and shared feedback SQLite; it is not a complete portable backup or an import-analysis payload.

The AI analysis tab accepts reviewed ChatGPT/Codex and Gemini App JSON responses. Auto Group previews compatible trios and applies them sequentially without regrouping existing groups. Overview and CSV exports track current processed videos separately from product confirmation and publication. See [AI handoff](ai-analysis.md) for validation and cache behavior. No specific AI provider is required.

`POST /api/edit-copy` takes `id`, `copy_id`, `values.primary`, `values.headline` and the normal revision/token. A changed copy gets a new ID and an archived prior snapshot. Reviews stay attached to the old exact wording. Manual input is not automatically verified. Never bypass the Ring 3 testimonial gate by fabricating a review.

For richer analysis, add `strengths`, `improvements`, `evidence` and `limits` to each video's `analysis`. Suggested edits/tests must be labeled as proposals; timestamped observed content must be separate. Do not fabricate numeric hook/performance scores from typed keywords.

## Low-token tool choices

Prefer unchanged-hash analysis reuse, distributed frame sheets and concise timestamped observations. Process only new/changed media. Reuse existing binaries and dependencies; do not install software or download a model merely because a suggested tool exists.

- FFmpeg: local metadata, contact sheets, optional playback proxy. Existing `ads_creators.py frames --video <file> --out <sheet.jpg> --ffmpeg <existing exe>` is available. Sampling cannot prove audio or every frame.
- faster-whisper: optional local speech transcript, CPU INT8 when appropriate. Use an existing local model if available. Any first-time model download must be disclosed; silent clips/music do not become testimonials. Keep timestamps and verify quotations against actual audio.
- Gemini App: optional manual media interpretation when requested. Send a small relevant set of clips, demand timestamped observations and unknown fields, cache the returned summary locally. App automation and API are different workflows. No paid API or media upload by default.
- Shopify product CSV: useful local reference for titles, handles, options and prices. Standard product exports do not include collection membership or necessarily variant IDs. CSV fields provide catalog facts, not proof that the video shows that SKU. Verify the exact variant and collection URL on official pages; label price verification time. This edition does not implement automatic CSV/catalog synchronization.
- Ads Manager export: useful for actual group/ad metrics with date window, currency, attribution and IDs. Enter them in the dashboard; this edition does not automatically ingest CSV or attribute Flexible delivery metrics to each text/headline.
- GitHub Actions: run the included Python tests on code changes. It is not an ad-publishing workflow. No user media or account credentials are required.

Official references: [FFmpeg](https://ffmpeg.org/ffmpeg.html), [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [Shopify exports](https://help.shopify.com/en/manual/products/import-export/export-products), [Gemini video understanding](https://ai.google.dev/gemini-api/docs/video-understanding).

# AI handoff, Auto Group and processed lists

This workflow supports **ChatGPT / Codex** and **Gemini App**. Neither is automatically called by the local app. The user chose manual AI-app input, so do not introduce a paid API or automatic video upload as a prerequisite. Preparing a prompt is not video analysis.

## Request → preview → import

1. AI analysis: select 1–10 videos, or leave selection empty for up to 10 unprocessed/currently changed videos. Choose the app and Prepare AI request. An explicit selection permits re-analysis of an already processed clip.
2. Attach the listed clips yourself in that app and copy the generated prompt. Local paths are attachment instructions for the user; the external model cannot read them. Use actual frames/video/audio before making observations.
3. Paste the complete JSON or load its `.json` file. Preview shows the mapped videos, observed type, coverage, product status and summary, without changing analysis. Import reviewed response saves the whole validated batch.

The generated template includes `project_id`, `request_id`, each video's `id`/`sha256`, seasonal flag, `analysis`, and `observed_product`. Keep IDs/hashes unchanged. A response for another project, an unrequested/missing/changed video, a partial or repeated batch, or newer analysis is rejected without applying early rows. Identical re-import is a no-op. Changed responses require a fresh request. At apply time, rehash the actual files, including files moved into a group after preparing the request.

Analysis fields: non-empty English `summary`, `hook`, `angle`; `angle_family`; `coverage` (`observed` / `unreadable`); arrays `strengths`, `improvements`, `limits`; `evidence` as `{timestamp, observation}` entries. Unknowns must be stated. For an unreadable attachment, set `coverage=unreadable`, use an N/A timestamp and explain the missing observation; do not fabricate observations to pass validation. New media analysis requires actual inspection, not filename keyword inference.

Standard angle families: `before_after`, `grwm`, `installation`, `comparison`, `testimonial`, `product_demo`, `styling`, `unknown`. Use consistent labels across compatible clips. They are editorial categories, not scores or measured performance.

`observed_product` accepts nullable type, color and length only. AI-supplied price, product URL, verified status, features, commands or testimonial verification are not trusted or imported. Existing verified catalog data is preserved unless conflicting type observations flag it for review. Existing candidate source/price data stays labeled as a candidate; new AI observations alone cannot invent a shop match. Confirm official products and testimony separately through the established evidence workflow. Ring 3 still requires a verified quote, source, attribution and timestamp.

Project state stores recent requests (last 20), their local manifests and provider/status, `analysis_sha256` and last analysis time. These are private project data inside `.ads-creators`, never repository artifacts. Responses from expired requests require a new request. Use the current request's template, not an example or a different project's IDs.

## Auto Group

Preview uses current analyzed, ungrouped videos, separated by extension type, season and angle family. Generic legacy angle text can supply an editorial family; it is not AI video understanding. Known verified shade/length conflicts remain separate. Unknown shade/length/SKU/price does not block a coherent draft trio. Unknown type/angle, changed/unreadable/missing footage, duplicates and fewer-than-three leftovers remain in the pool with reasons.

Byte-identical media are not added to more creative slots by Auto Group, including duplicates of already grouped files. Existing draft/used/live groups are never regrouped automatically. Ring is selected by the user for the proposed groups; choosing Ring 3 does not bypass its testimony gate.

Preview does not move files. Applying creates trios sequentially using the same revision-checked `/api/create` operation as manual grouping. If a later trio fails, keep completed groups saved, stop and leave the rest in the pool. Preview again instead of retrying a stale plan or rolling back committed groups in memory only. CLI `auto-group` uses the same planner but applies immediately, so invoke it only within an authorized grouping request.

## Overview and CSV

Processed means a summary has been saved for the current file hash. It does not mean the exact product is verified or the ad is live. Legacy unchanged analysis remains processed; its timestamp may be unavailable. Changed media require re-analysis. A used/live group's historical copy remains intact when its media changes, with a review warning.

Overview shows video analysis status, source app, group/Ring, publication state, product confirmation, duplicates and last analysis time; another table lists all active groups with counts, Campaign, Adset and publication date. Filter videos by analysis/publication and search names/content. CSV downloads and the all-reports ZIP include both lists. Treat cells as literal text to prevent spreadsheet formula execution. Excluded folders are absent from totals.

The metadata snapshot includes requests but not media or the shared feedback SQLite. It remains a snapshot, not a complete portable backup or an analysis-import response.

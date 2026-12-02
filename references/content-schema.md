# Local app workflow and analysis schema

```text
python scripts/flexible_app.py init --root "D:\Creative"
python scripts/flexible_app.py export --root "D:\Creative" --out "<scratch>/project.json"
python scripts/flexible_app.py import --root "D:\Creative" --analysis "<scratch>/analysis.json"
python scripts/flexible_app.py auto-group --root "D:\Creative"
python scripts/flexible_app.py serve --root "D:\Creative" --no-browser
```

`init` scans media and persists IDs/hashes. `export` supplies those IDs and prior state to Codex. `import` requires an existing ID/path and matching SHA-256. Codex analyzes media and verifies source pages; the app does not hallucinate product matches or scrape the shop. `auto-group` is optional and leaves unmatched/leftover videos in the pool. Grouping moves videos, so use only within the user's source and requested scope.

Import shape below is illustrative. Replace example values with actual observed evidence; omit testimonial entirely when unavailable.

```json
{"videos":[{
  "id":"observed-video-id",
  "sha256":"observed-content-hash",
  "seasonal":false,
  "analysis":{
    "summary":"Observed scenes in English",
    "hook":"Observed opening and timing",
    "angle":"Supported creative angle",
    "limits":"Representative frames, no audio transcription",
    "testimonial":{"verified":true,"quote":"Actual source words","attribution":"Verified speaker","source":"Source video ID/path","timestamp":"00:12–00:17"}
  },
  "product":{
    "status":"verified",
    "title":"Official English product title",
    "type":"Genius Weft",
    "color":"Verified shade and code",
    "length":"22 inch",
    "variant_id":"verified-variant-id",
    "price":99.5,"currency":"USD","price_kind":"exact",
    "verified_at":"2026-12-01T10:00:00+00:00",
    "url":"https://shop.macsarahair.com/products/verified-slug",
    "collection_url":"https://shop.macsarahair.com/collections/verified-slug",
    "features":["Verified English feature"],
    "match_note":"Timestamp/label, variant and source URL supporting this match"
  }
}]}
```

`status=verified` needs evidence for the video-to-product match, not merely a similar-looking SKU. Otherwise use `needs_review`. Price may be null; `from` is a starting product price, not the observed length/weight price. `exact` requires a variant ID. Do not use example quotes/features as facts. Official URLs must be observed and must not redirect to an unrelated page.

State includes videos, groups, Rings, reviews, historical events, scan coverage and revision. Groups have three distinct IDs, Ring ID, name, status (`draft`,`used`,`live`), date (`YYYY-MM-DD`), Campaign/Adset and two current copy records. Old versions retain their IDs and text. Reviews store separate stars, editorial verdict, metrics, scope, currency, period and attribution. Editing one review updates the same record rather than creating extra learning votes.

Files move with a transaction journal into `Flexible Ads/<stable-group-id-prefix>/`. Names are metadata, not paths. Dissolving returns files without overwriting; missing media trigger dissolution on refresh/reopen. Only empty app-created folders may be removed. Historical group snapshots/reviews are preserved.

Project JSON stays under `.ads-creators`. Shared SQLite feedback stays under `~/Documents/Codex/AdsCreators/`, separate from packaged skill files. Local pattern ranking filters by Ring meaning/product type and uses text/headline stars separately. No per-asset causality is inferred from group metrics.

On Windows, run the server hidden with a known Python executable; use a chosen loopback port when a stable URL matters. Do not expose LAN access. Host/Origin checks, a per-session mutation token and revision checks protect local changes. Video routes support Range requests; “Open original” is the codec fallback. No video bytes are sent to a remote generation API.

Draft preview exception authorized by the user: incomplete shade/length/SKU/price does not block editorial grouping. Groups use `match_status=pending_confirmation`, display their uncertainties and generate copy only from supported product type and generic selection benefits. Product records remain needs_review, never relabeled verified merely to pass grouping.

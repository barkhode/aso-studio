# Local engine

Use Python 3.10 or newer on macOS or Linux. Run from this directory's parent or pass the absolute path to `scripts/studio.py`. Capture requires the appropriate external device tools. Stills require Python Playwright and Chromium. Motion requires FFmpeg and ffprobe with libx264, AAC, drawtext, bbox and freezedetect. Standard-library analysis works without media dependencies.

```sh
python3 scripts/studio.py doctor
python3 scripts/studio.py init ./work
python3 scripts/studio.py scan ./mobile --out ./work/scan.json
python3 scripts/studio.py listing ./work/listing.json ./preflight --strict
python3 scripts/studio.py build ./work/batch.json ./review-01
```

Before running the last two commands, replace sample data. Copy working takes beside their plans. The starter creative and edit plans use fictional examples with no media, to prevent accidental publication. Delete unused nodes and keys. [Batch format](../assets/batch.json) expects one listing and zero or more creative and video plans for the same string build and locale. One batch per locale. Keep revisions separate. Use the parent batch folder or a subfolder for plans. Use relative filenames below each plan for media. A supported loop entry is `{"placement":"header","creative":1,"seconds":6}` where 1 is the first creative plan. Render that dedicated PNG first within the same batch.

Output includes metadata, individual creator folders, QA records, `review.html`, and a final `manifest.json` with SHA-256 hashes and review notes. Open the HTML inside its output folder. It simulates narrow copy and sample media placements only. Official previews remain essential. Absence of the final manifest means an incomplete batch. Never reuse an output directory. The reporting tools can flag gaps but cannot certify claims, brand rights or live eligibility.

## Local API over standard input

Pass newline-delimited JSON to `python3 scripts/studio.py api`. Read one response per line. Use a trusted local client only. An operation can read or write local files or operate a device under your permissions. No HTTP listener, remote authentication or upload service is included. Restrict requests to known operations and approved paths. No shell interpolation is used. Do not forward requests from untrusted sites or imported project data.

```json
{"id":"check","op":"doctor","args":[]}
{"id":"copy","op":"listing","args":["work/listing.json","preflight-02","--strict"]}
{"id":"release","op":"build","args":["work/batch.json","review-02"]}
```

Supported operations are doctor, init, scan, research, listing, capture, creative, video, loop, measure and build. Use `python3 scripts/studio.py COMMAND --help` for arguments. Responses include `id`, `ok`, `code`, `diagnostic` and, for executed commands, `result`. A zero status indicates completion, even when missing data is recorded in a draft. Use listing --strict to treat gaps and warnings as failing preflight. Keep diagnostic logs private. Most commands are offline. Research with an explicit Apple public lookup makes a catalog request.

## Release boundary

A language-model agent researches, evaluates evidence, writes copy and chooses layouts. The engine validates, renders and exports. It cannot autonomously attest to permissions or observe private analytics. Map reviewed Apple text to app information and version localization records separately. Apple screenshots and app previews have distinct upload workflows. Confirm current endpoint coverage before handling new placements. On Play, use a draft edit, verify listing language, validate images and review the diff before any authorized commit. No submission commands are included. Consult [Apple API](https://developer.apple.com/documentation/appstoreconnectapi) and [Google Play Developer API](https://developers.google.com/android-publisher/api-ref/rest).

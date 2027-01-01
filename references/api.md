# Local engine

Use Python 3.10 or newer on macOS or Linux. Run from this directory's parent or pass the absolute path to `scripts/studio.py`. Capture requires the appropriate external device tools. Stills require Python Playwright and Chromium. Motion requires FFmpeg and ffprobe with libx264, AAC, drawtext, bbox and freezedetect. Standard-library analysis works without media dependencies.

```sh
python3 scripts/studio.py doctor
python3 scripts/studio.py init ./work
python3 scripts/studio.py scan ./mobile --out ./work/scan.json
python3 scripts/studio.py listing ./work/listing.json ./preflight --strict
python3 scripts/studio.py build ./work/batch.json ./review-01
```

Before running the last two commands, replace sample data. Copy working takes beside their plans. The starter creative and edit plans use fictional examples with no media, to prevent accidental publication. Delete unused nodes and keys. [Batch format](../assets/batch.json) expects one listing and zero or more creative, campaign and video plans for the same string build and locale. One batch per locale. Keep revisions separate. Use the parent batch folder or a subfolder for plans. Use relative filenames below each plan for media. A supported loop entry is `{"placement":"header","creative":1,"seconds":6}` where 1 is the first creative plan. Render that dedicated PNG first within the same batch.

Output includes metadata, individual creator folders, QA records, `review.html`, and a final `manifest.json` with SHA-256 hashes and review notes. Open the HTML inside its output folder. It simulates narrow copy and sample media placements only. Official previews remain essential. Absence of the final manifest means an incomplete batch. Never reuse an output directory. The reporting tools can flag gaps but cannot certify claims, brand rights or live eligibility.

## Compare three creative directions

Use `campaign` to explore a sequence across three visual treatments. Use `creative` for a single layout plan or a shorter gallery. Keep one language, platform, device class and build per plan. See the [art direction guide](creative.md) for shot evidence, protected crops, artwork rights and examples.

```sh
python3 scripts/studio.py campaign ./work/plan.json --brief
python3 scripts/studio.py campaign ./work/plan.json ./concepts-01
```

The brief returns suggested directions, palettes, typography, composition notes and optional supporting-art prompts. It makes no image service calls. The render needs matching local media, licensed fonts, Playwright and Chromium. Review `review.html`, `qa.json`, the mood boards, individual exports and the lead variations. Keep the input JSON and source files for revisions. Run a revised plan into a fresh folder. Review samples in the actual store preview before signoff.

To build alongside listing data, put `"campaign": ["plan.json"]` in the batch and match the listing’s build and locale. For multiple locales, use the separate manifest command with a JSON file containing `{"plans":["en-US.json","es-MX.json"]}`. Each entry points to a fully localized plan under that manifest’s directory. The runner renders supplied copy and captures. Translate and check each plan independently.

```sh
python3 scripts/studio.py campaign ./work/locales.json ./concepts-regional --locales
```

Run `video` separately for approved in-app recordings. Use the same audience, build and localized promise as the winning still concept. A generated backdrop, storyboard or gallery is never app footage.

## Local API over standard input

Pass newline-delimited JSON to `python3 scripts/studio.py api`. Read one response per line. Use a trusted local client only. An operation can read or write local files or operate a device under your permissions. No HTTP listener, remote authentication or upload service is included. Restrict requests to known operations and approved paths. No shell interpolation is used. Do not forward requests from untrusted sites or imported project data.

```json
{"id":"check","op":"doctor","args":[]}
{"id":"copy","op":"listing","args":["work/listing.json","preflight-02","--strict"]}
{"id":"ideas","op":"campaign","args":["work/plan.json","--brief"]}
{"id":"design","op":"campaign","args":["work/plan.json","concepts-02"]}
{"id":"markets","op":"campaign","args":["work/locales.json","regional-02","--locales"]}
{"id":"release","op":"build","args":["work/batch.json","review-02"]}
```

Supported operations are doctor, init, scan, research, listing, capture, creative, campaign, video, loop, measure and build. Use `python3 scripts/studio.py COMMAND --help` for arguments. Responses include `id`, `ok`, `code`, `diagnostic` and, for executed commands, `result`. A zero status indicates completion, even when missing data is recorded in a draft. Use listing --strict to treat gaps and warnings as failing preflight. Keep diagnostic logs private. Most commands are offline. Research with an explicit Apple public lookup makes a catalog request.

## Release boundary

A language-model agent researches, evaluates evidence, writes copy and chooses layouts. The engine validates, renders and exports. It cannot autonomously attest to permissions or observe private analytics. Map reviewed Apple text to app information and version localization records separately. Apple screenshots and app previews have distinct upload workflows. Confirm current endpoint coverage before handling new placements. On Play, use a draft edit, verify listing language, validate images and review the diff before any authorized commit. No submission commands are included. Consult [Apple API](https://developer.apple.com/documentation/appstoreconnectapi) and [Google Play Developer API](https://developers.google.com/android-publisher/api-ref/rest).

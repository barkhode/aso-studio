<p align="center">
  <img src="docs/media/hero.svg" width="100%" alt="ASO Studio by barKHODE. App Store optimization for Claude Code, Codex and Python, illustrated with Repdeck timer screenshots.">
</p>

<p align="center">
  <strong>One workflow for Apple App Store and Google Play listings.</strong>
</p>
<p align="center">
  <a href="#quickstart">Quickstart</a> &nbsp; · &nbsp;
  <a href="#see-the-output">Example gallery</a> &nbsp; · &nbsp;
  <a href="#run-on-your-app">Your first audit</a> &nbsp; · &nbsp;
  <a href="#local-api">API</a> &nbsp; · &nbsp;
  <a href="#field-guides">Guides</a>
</p>

ASO Studio turns a mobile project and real screen captures into a store listing you can review locally. Claude Code or Codex traces the features, researches the market and drafts the copy. The Python tools check field limits, render artwork, edit video and package the results.

**Python 3.10+** &nbsp; / &nbsp; **macOS and Linux** &nbsp; / &nbsp; **No store credentials needed**

## Quickstart

Clone the project and check the tools on your machine.

```bash
git clone https://github.com/barkhode/aso-studio.git
cd aso-studio
python3 ASO-Studio.py doctor
```

Install the agent commands for your user account. Use `--target claude` or `--target codex` to install only one. Add `--dry-run` to inspect the destinations first.

```bash
python3 ASO-Studio.py install --target both
```

| In your app project | Start with |
| --- | --- |
| Claude Code | `/aso-studio` |
| Codex | `$aso-studio` |
| Terminal | `python3 ASO-Studio.py --help` |

The CLI works independently of either agent. The [single-file distribution](ASO-Studio.py) includes the engine, guides, templates and example. The installer preserves existing edits and never downloads dependencies.

## See the output

The example builds a fictional interval timer called **Repdeck**. It records a working session, captures the interface in six states and renders separate sets for Apple and Google Play.

![Repdeck screenshot sequence showing a work timer, the editor, rest, presets, controls and weekly progress](docs/media/screens.svg)

**Try the demo** with Python Playwright, Chromium and an FFmpeg installation that includes `ffprobe`, `libx264`, AAC, `drawtext`, `bbox` and `freezedetect`. Use an isolated Python environment.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install playwright
python3 -m playwright install chromium
python3 ASO-Studio.py demo ./timer-demo
```

Open `timer-demo/review/review.html` in your browser. Use a new directory for each run. Inter is the example typeface. A system fallback can change line breaks and crops.

| Output | What to inspect |
| --- | --- |
| **Listing** | Localized text files, field counts, missing values and policy warnings |
| **Artwork** | Screenshot galleries, Apple header and search art, universal image, Play feature graphic |
| **Motion** | A 17.5-second preview, six-second header loop, poster and inspection frames |
| **Review** | Narrow-screen simulations, safe areas, file hashes and a QA manifest |

The sample uses synthetic data and is marked **DEMO ONLY**. Replace it with native captures and cleared media before submission. The silent demo track triggers an audio bitrate warning by design.

## Run on your app

Open the app project in your agent and start with a concrete brief.

> Audit the US English release. Verify each advertised feature in the build, flag subscription limits and compare three relevant competitors. Propose three titles and choose one. Prepare store copy, six screenshots, header and search artwork, a preview video and one conversion test. Keep the work local and flag any missing evidence.

**Prefer the CLI?** Create a private workspace outside the app and index the source without running it.

```bash
python3 ASO-Studio.py init ../store-brief
python3 ASO-Studio.py scan ../my-mobile-app --out ../store-brief/scan.json
```

Edit the generated templates. Match the build and locale across plans, place the source media beside each plan, and remove unused placements. Then run the checks and build a review folder.

```bash
python3 ASO-Studio.py listing ../store-brief/listing.json ../copy-check --strict
python3 ASO-Studio.py build ../store-brief/batch.json ../store-review
```

A scan identifies code worth checking. A release build establishes what customers can use. Verify account tiers, geography, feature flags, permissions and purchase requirements before publishing a claim.

## Field guides

| Task | Guide | CLI command |
| --- | --- | --- |
| Trace screens, routes and paywalls | [Source audit](references/audit.md) | `scan` |
| Compare search terms by market | [Keyword research](references/research.md) | `research` |
| Write and validate localized fields | [Store settings](references/stores.md) | `listing` |
| Compose screenshots and placement art | [Creative production](references/creative.md) | `creative` |
| Record, cut and inspect footage | [Motion and capture](references/video.md) | `capture` · `video` · `loop` |
| Compare performance exports | [Measurement](references/measure.md) | `measure` |
| Automate a release review | [Batch and API](references/api.md) | `build` · `api` |

Each guide is also available offline. Try `python3 ASO-Studio.py guide stores`.

## Local API

Send a JSON object per line over standard input. Each response includes the request ID, status, exit code and diagnostic information.

```bash
python3 ASO-Studio.py api <<'JSON'
{"id":"environment","op":"doctor","args":[]}
{"id":"inventory","op":"scan","args":["./examples/repdeck"]}
JSON
```

Use a trusted local client. Requests run with your file permissions and can interact with prepared test devices. There is no public server or store publishing command. Research uses supplied data unless you explicitly request a public Apple catalog lookup. Live search-volume and ranking data require an external source.

## Development

Run the offline regression suite from the project root. Enable the optional render test once the media dependencies are installed.

```bash
python3 -B -m unittest discover -s tests -v
ASO_TEST_MEDIA=1 python3 -B -m unittest discover -s tests -v
```

Keep real project indexes, user records, recordings, private metrics and credentials out of public issues and commits. For bugs, include the command, operating system, Python version and a minimal reproduction with synthetic data.

---

<p align="center">Built by <a href="https://github.com/barkhode"><strong>barKHODE</strong></a> for mobile teams.</p>

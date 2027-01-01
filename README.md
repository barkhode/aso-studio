<p align="center">
  <img src="docs/media/hero.svg" width="100%" alt="ASO Studio 2.0 by barKHODE. A continuous running track crosses three campaign posters.">
</p>

<p align="center">
  <strong>Three art directions from your real app. Built for Claude Code and Codex.</strong>
</p>
<p align="center">
  <a href="https://skills.sh/barkhode/aso-studio/aso-studio">Skills.sh</a> &nbsp; · &nbsp;
  <a href="#quickstart">Quickstart</a> &nbsp; · &nbsp;
  <a href="#see-the-output">Example gallery</a> &nbsp; · &nbsp;
  <a href="#run-on-your-app">Your first audit</a> &nbsp; · &nbsp;
  <a href="#local-api">API</a> &nbsp; · &nbsp;
  <a href="#field-guides">Guides</a>
</p>

ASO Studio turns a mobile project and real screen captures into a store listing you can review locally. Claude Code or Codex traces the features, researches the market and drafts the copy. The Python tools check field limits, render artwork, edit video and package the results.

**Python 3.10+** &nbsp; / &nbsp; **macOS and Linux** &nbsp; / &nbsp; **No store credentials needed**

## Quickstart

Choose **one** install path. The skill works from pasted briefs. For source analysis and rendering, the agent can use the included Python tools in an authorized environment.

### Install in a project

Run this from your app folder with a current Node.js installation. Select the agents you use. For a preview of available skills, add `--list`.

```bash
npx skills add barkhode/aso-studio --skill aso-studio -a claude-code codex
```

In a new session use `/aso-studio` in Claude Code or `$aso-studio` in Codex. [Read the skill](plugins/aso-studio/skills/aso-studio/SKILL.md) and [privacy notice](PRIVACY.md).

### Install as a plugin

These commands install directly from the **barKHODE GitHub repository**. They work independently of the public directory review process.

**Claude Code** · In version 2.1.275 or newer, use the one-step install below. The plugin command is `/aso-studio:aso-studio`.

```text
/plugin install aso-studio --marketplace barkhode/aso-studio
```

**Codex CLI** · Add the repository as a plugin source and install ASO Studio.

```bash
codex plugin marketplace add barkhode/aso-studio
codex plugin add aso-studio@barkhode
```

The portable package uses supplied market data and cleared screenshots or recordings. It has no device control or live catalog lookup. The full CLI below also supports optional capture on test devices, an explicit Apple public lookup, and a reproducible demo.

**Review the packages** · [Claude Code ZIP](https://barkhode.github.io/aso-studio/packages/aso-studio-claude-2.0.0.zip) · [OpenAI ZIP](https://barkhode.github.io/aso-studio/packages/aso-studio-openai-2.0.0.zip) · [SHA-256 checksums](https://barkhode.github.io/aso-studio/packages/SHA256SUMS)

The [Claude directory edition](directory/claude) works in conversation only. It prepares copy, evidence checks, storyboards and measurement plans. Choose a direct install above if you need the Python helpers. Directory publication is subject to each platform’s review.

### Standalone Python and personal installation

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

### Repdeck · one workout, three directions

The same six captures tell a different story in each column. Race day enlarges the countdown. Studio treats it like a watch face. Trackside connects each group of three with one continuous running track.

| Race day | Studio | Trackside |
| --- | --- | --- |
| [![Timing and intervals in lime and black](docs/media/race.jpg)](docs/media/race.jpg) | [![An editorial timer in warm paper and lilac](docs/media/studio.jpg)](docs/media/studio.jpg) | [![A terracotta track runs behind six real demo states](docs/media/track.jpg)](docs/media/track.jpg) |

[**Compare all three at full size**](https://barkhode.github.io/aso-studio/#showcase) · [Art direction guide](references/creative.md) · [Campaign inputs](assets/creative.json)

Version 2.0 samples colors from your captures and recommends three of eight directions using your audience, category and voice. Supply a protected crop, local artwork with rights information and a claim source for each feature. For optional original illustration or photography, use the supporting-art prompts in a generation tool you choose. No external model call, hidden upload or store login is required.

Each campaign includes a light and dark review page, editable plan, placement art when supplied, mood boards, a separate lead treatment, and a scored layout report. A bounded repair pass can improve the composition. It never writes evidence or approves a listing. The score measures geometry and repetition within a set. Judge the actual designs and test conversion separately.

**Try the demo** with Python Playwright, Chromium and an FFmpeg installation that includes `ffprobe`, `libx264`, AAC, `drawtext`, `bbox` and `freezedetect`. Use an isolated Python environment.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install playwright
python3 -m playwright install chromium
python3 ASO-Studio.py demo ./timer-demo
```

Open `timer-demo/review/review.html` in your browser. Use a new directory for each run. Open the campaign links to inspect all three directions. The example renders Latin text with [bundled OFL fonts](references/fonts.md) and system fallbacks. Trackside uses an original generated running-track background. Captures and the screen recording come from the included fictional timer.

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
python3 ASO-Studio.py campaign ../store-brief/creative.json --brief
python3 ASO-Studio.py listing ../store-brief/listing.json ../copy-check --strict
python3 ASO-Studio.py build ../store-brief/batch.json ../store-review
```

To render only the creative review, use `python3 ASO-Studio.py campaign ../store-brief/creative.json ../concepts`. For a machine-readable failure after rendering unresolved checks, add `--strict`. Each locale needs approved localized copy and captures. Use the [multi-locale manifest](references/api.md) to render multiple sets in one run.

A scan identifies code worth checking. A release build establishes what customers can use. Verify account tiers, geography, feature flags, permissions and purchase requirements before publishing a claim.

## Field guides

| Task | Guide | CLI command |
| --- | --- | --- |
| Trace screens, routes and paywalls | [Source audit](references/audit.md) | `scan` |
| Compare search terms by market | [Keyword research](references/research.md) | `research` |
| Write and validate localized fields | [Store settings](references/stores.md) | `listing` |
| Compose screenshots and placement art | [Creative production](references/creative.md) | `campaign` · `creative` |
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

The package in [plugins/aso-studio](plugins/aso-studio) is self-contained. Edit source modules, templates and field guides at the repo root. Refresh the bundled offline copies with `python3 tools/marketplace.py --sync`. Edit the skill text and manifests directly. The tests verify resource integrity and installation into a clean folder.

To build separate Claude and OpenAI test archives, run `python3 tools/marketplace.py --out dist/review-01` with a fresh destination. Check Claude's directory requirements separately with `python3 tools/marketplace.py --check-directory` and `claude plugin validate directory/claude --profile directory --strict`. Provider review and verified publisher access are separate steps.

Run the offline regression suite from the project root. Enable the optional render test once the media dependencies are installed.

```bash
python3 -B -m unittest discover -s tests -v
ASO_TEST_MEDIA=1 python3 -B -m unittest discover -s tests -v
```

Keep real project indexes, user records, recordings, private metrics and credentials out of public issues and commits. For bugs, include the command, operating system, Python version and a minimal reproduction with synthetic data.

---

<p align="center">Built by <a href="https://github.com/barkhode"><strong>barKHODE</strong></a> for mobile teams.</p>

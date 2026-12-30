# Contributing to ASO Studio

Use a fresh checkout with Python 3.10 or later on Linux or macOS. The basic suite has no third-party dependencies. Work on a branch and use synthetic data.

## Where to make changes

| Area | Source |
| --- | --- |
| CLI, API, installers and demo entry point | `tools/launcher.py` |
| Store checks, capture, rendering and analysis | `scripts/` |
| Editable plans | `assets/` |
| Offline documentation | `references/` |
| Browser rehearsal and fictional listing | `examples/repdeck/` |
| Regression coverage | `tests/` |
| Public site and README graphics | `docs/` |

Edit the source files, then rebuild the distribution. It contains readable copies of the modules, templates, guides and example. The bundle check detects drift.

```bash
python3 tools/bundle.py
python3 tools/bundle.py --check
python3 -B -m unittest discover -s tests -v
git diff --check
```

For media changes, install the [demo prerequisites](README.md#see-the-output) and run the additional checks.

```bash
ASO_TEST_MEDIA=1 python3 -B -m unittest discover -s tests -v
python3 ASO-Studio.py demo ./timer-demo-review
```

Inspect the rendered contact sheet, original exports, poster, safe areas and playback. Use a fresh folder on each run. Mention any missing hardware or untested display sizes in your pull request.

## What to include

- Describe the problem using a minimal example and state how to reproduce it.
- For changes to field limits, metrics or eligibility, link the current first-party documentation and include a boundary test.
- Explain changes to generated output. Include a before-and-after visual only for assets you can publish.
- Preserve offline behavior and explicit control of store operations.

## Sharing safely

Keep private app source, device identifiers, captures, signing materials, support tickets and analytics exports out of public issues. Never paste access tokens. Replace customer information with invented records before sharing a reproduction. If a bug could expose private data, use a private reporting channel with the maintainer instead of a public issue.

# ASO Studio 2.0

Build three distinct visual treatments from matching app screens. Choose an audience, mark the proof in each crop, and compare the gallery, alternate lead, mood boards and review checks in light or dark mode. The portable renderer works offline with locally installed Playwright and Chromium. Read the [creative guide](skills/aso-studio/references/creative.md) and [font notices](skills/aso-studio/references/fonts.md) for details.

Prepare an App Store or Google Play listing from a release brief. ASO Studio compares title options, writes localized metadata, checks keyword budgets, and identifies which claims need stronger evidence. Each proposed screenshot ties a customer benefit to an actual screen. A preview plan includes the sequence, timing and poster choice.

## Install directly from GitHub

In Claude Code 2.1.275 or later, run the following command.

```text
/plugin install aso-studio --marketplace barkhode/aso-studio
```

In Codex, use the [repository setup guide](https://github.com/barkhode/aso-studio#quickstart). Choose one installation route to avoid duplicate skills.

## Try it

- “Our interval timer lets runners change work and rest periods. Draft three names and a subtitle for the US App Store. Explain which one to test.”
- “Review this Google Play listing against these release notes. Flag anything that only paying users can do.”
- “Plan a six-panel gallery and a 20-second app preview from the supplied captures. Tell me what extra footage is missing.”

Start with a short description, platform, target market and the capabilities customers can use today. You can receive copy and a creative plan directly in the conversation.

## Optional file processing

With permission, the bundled Python tools scan selected app files without launching the app. They check listing fields, analyze supplied CSVs, render media and produce a private review folder. This requires Python 3.10 or later on macOS or Linux. Screenshot rendering also needs Python Playwright and Chromium. Video work requires FFmpeg and ffprobe with libx264, AAC, drawtext, bbox and freezedetect. The plugin does not install software, record a device, contact store APIs or submit an app.

Use rights-cleared test captures and anonymized inputs. Work stays in the selected environment subject to your agent host’s policies. Review all claims, rights, accessibility, crops and store rules before release. ASO Studio cannot predict search rank or approval.

[Privacy](https://github.com/barkhode/aso-studio/blob/main/PRIVACY.md) · [Support](https://github.com/barkhode/aso-studio/issues) · [Interactive example](https://barkhode.github.io/aso-studio/)

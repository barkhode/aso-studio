# Still-image production

## Start with the buyer's question

Use one verified job per opening set. Write the first concrete result in ordinary customer language. For example, if the app really finds saved screenshots by text, show the matching receipt for “Find a receipt by word”. An empty library proves little. Rehearse the path, populate test content and match the visible state to the headline.

| Panel | Customer question | Action to capture |
|---|---|---|
| 1 | Will this solve my problem? | Show the desired end state at a glance. |
| 2 | How do I get it? | Show the decisive control or interaction. |
| 3 | What makes it worth switching? | Demonstrate a distinct capability. |
| 4 | Does it fit my day? | Show a familiar trigger or useful preset. |
| 5 | What if I need control? | Show an adjustment, recovery or meaningful constraint. |
| 6 | Why keep using it? | Show follow-through, history or the next job. |

Use only as many distinct panels as the product supports. On a marketplace, separate buyer and seller intent. On a utility, show input, transformation and result. On a creative app, showcase cleared original output and the real editor. Avoid guarantees and unaudited customer numbers. Never reuse a competitor's mascot, screen, review or brand asset.

Borrow visual structure from inspiration. For a forms product, alternate a large dashboard with the published link and the received response. For travel, let a route connect independent cards while the active plan and data balance stay legible. For services, distinguish the one action that matters with type color. For playful habits, use a rights-cleared mascot as an accent to the real timer. Do not inherit stars, badges, external marks, income figures or limitless claims. Use a visual bridge only for decoration. Each image must work alone, in a different order, and with the first screenshot displaced by a preview.

## Prepare and render

1. Use matching native screenshots for each version, device class, locale and platform. Capture the application in use. Leave debug tools, cursors, private names, debug accounts, personal notifications and clipped permission sheets out. When the first layout cannot be verified, use the actual approved raw capture. Keep captions and masks separate from app pixels.
2. Use a local Python environment with `python3 -m pip install playwright` and `python3 -m playwright install chromium` if needed. Set `ASO_CHROMIUM` to a known trusted Chromium executable to select a local installation. Use a locally installed and licensed font with the required glyphs. The browser renders offline.
3. Copy [the plan](../assets/creative.json) beside source media. Use `python3 scripts/creative.py PLAN.json NEW_FOLDER`. Resolve relative input files below the plan directory. Only PNG and JPEG input are supported. One plan covers one platform, device and language. Set `source_kind` to `device` only for approved, verified materials from that target. Keep `demo` for concepts or simulated captures. Demo exports bear a visible mark.
4. Use the plan as the editable source. Run a second plan for a treatment with one changed component. No image compositing can verify that the output still tells the truth. Open the actual files, review the proof below and record decisions.

| Option | Values |
|---|---|
| platform / device | apple / iphone, ipad, duo-inner or duo-outer. play / phone or tablet. Portrait presets respectively 1320×2868, 2064×2752, 2007×2853, 1398×2034, 1080×1920 and 1440×2560. `orientation: landscape` swaps sides. Check Play tablet eligibility and the actual aspect separately. |
| palette | `track`, `tide`, `paper`, `pop`. Optional `colors` per shot or art placement is an array of four #RRGGBB colors for background, text, emphasis and ribbon. Match the product. |
| font / ribbon | Local font family name and a Boolean for the spanning curve. Default Inter and true. Optional rights-cleared `backdrop` on any composed shot. Set ribbon false for an edge-to-edge illustration spanning a sequence. Supply individual slices and verify contrast. Optional supplied transparent `sticker` on an Apple shot. Use only if no key element is hidden. |
| shots | Array containing `file`, `headline` and `alt`. Use JSON newline escapes for line breaks. `emphasis` is one exact substring. Keep lines short. Use a maximum of two lines on Play and wide screens. `align` is center or start. |
| layout | top, bottom, full or Apple tilt. Full shows the unannotated source using contain, with the headline retained only in the plan. `fit:true` limits the image height in composed layouts. Use fit before reducing legibility. Choose full for dense landscapes, match aspect exactly and recapture different device classes. |
| art | Optional standalone placements, each with a local `file` and optional full-bleed `backdrop`. For precise crops specify `crop:[x,y,width,height]` in source pixels. Optional `circle:true` clips that crop. `pair` is a second foreground object with its own file and optional crop. A pair must communicate one idea. |
| QA | `draft/` or `demo-only/` files, `qa.json` with dimensions, input and output hashes, alt text and warnings, plus `review/` contact sheet and placement guides. Never upload a guide, montage, mock listing or demo file. |

Example art object for Apple. The files must exist and the crop must be meaningful on this capture.

```json
{"header":{"file":"brand-lockup.png","backdrop":"scene.jpg"},"search":{"file":"result.png","crop":[90,540,1100,620]},"universal":{"file":"key-art.png"}}
```

Use `{"feature":{"file":"art.png","alt":"Describe the feature shown"}}` on Google Play. Omit any unused placements. A campaign can use one reusable Apple universal image or two specific assets. Preview alternate safe areas before selecting.

## Placement rules

Check [Apple image and motion sizes](https://developer.apple.com/help/app-store-connect/reference/app-information/creative-assets-specifications), [placement guidance](https://developer.apple.com/app-store/asset-best-practices/), [screenshot sizes](https://developer.apple.com/help/app-store-connect/reference/app-information/screenshot-specifications/), [review 2.3](https://developer.apple.com/app-store/review/guidelines/) and [Google requirements](https://support.google.com/googleplay/android-developer/answer/9866151?hl=en) on each release. These presets cover common phones and tablets. Check separate games and form-factor requirements. For Duo, verify both screens and the April 2027 SDK-linked transition in Apple's live table.

| Placement | Export | Art safe area in pixels, x / y / width / height |
|---|---|---|
| Apple product page header | 3840 × 1646 PNG | 1097 / 493 / 1646 / 661 |
| Apple search | 3840 × 2560 PNG | 836 / 765 / 2168 / 1030 |
| Apple universal still | 5244 × 2950 PNG | 1921 / 660 / 1402 / 962 |
| Play feature | 1024 × 500 RGB PNG | Internal composition guide only. Check central player and edge crops. |

Make the brand recognizable in the header. Put proof of the searcher's job in search. Use one centered idea with expendable edges, minimal localized words, and separate fallbacks. Keep Apple creative suitable for 4+. Omit store badges, other platforms, recognitions, prices, URLs and promotions. In App Store Connect use Asset Library, then Product Page Information → Header and Search Results. Preview every language and device. Treat selection and review as separate steps. If absent, check role, platform, release state and rollout. Never fill a missing slot by uploading it as a screenshot.

## Review at realistic size

- Read the first 1–3 panels at about 110–135 px per image on a phone. Hide the others and ask a new viewer what the app does. Check a first-view alternative with a video poster or dedicated search art. Inspect the full-size version for mistakenly hidden UI. Confirm the mark, safe region and app name work together.
- Review rendered glyphs and natural line breaks with a fluent speaker. Compare device captures for truncation, reading order and changes in data formats. Check actual contrast visually, even when the flat background contrast check passes. Look for mismatched color on devices.
- Play favors clear active UI with little decoration, no perspective or hardware. Keep taglines within 20%. Aim for four or more 9:16 or 16:9 images for supported app recommendations. Supply alt text. Verify file and device eligibility. Where the feature needs a subscription or separate purchase, make the condition obvious.
- Export each image separately, keep the source plan, record input rights and flag any uncertain area. Reject assets with inaccurate functionality, CTA imitations, leaked personal data or proofs that contradict the text.

# Capture and edit store videos

Use Python 3 with FFmpeg 6+ and ffprobe on PATH. Check for libx264, AAC, drawtext and the bbox filter. Work locally with cleared material. Use fresh output directories. These tools neither upload nor submit assets.

## 1. Plan the story before capture

Keep the two Apple formats separate. A header or search loop sets the scene. An app preview demonstrates working features through screen recordings. Never substitute a motion poster, competitor footage, AI-generated interface, static screenshot sequence, or device mockup for the app preview.

- Write a cut list per feature with a tested build, locale, user state, device, access restrictions, interaction, result, timestamps and evidence reference. Prefer a completed outcome immediately, one decisive action, then the payoff. Example timing for a task tool is 0–5 seconds showing a prepared day, 5–12 scheduling an item, and 12–20 showing it on the calendar.
- Design for silent playback. Use captions only for context or disclosure. Keep controls and results visible. For Apple, disclose required login, purchases and subscriptions in the footage. Avoid pricing, rankings, unverified accolades, timely promotions and calls to install.
- Use cleared visuals, demo accounts, synthetic records and approved audio. Remove notifications, debug banners, real location, account data and secrets. Review the whole recording locally. Re-capture bad takes. Media tooling cannot verify content or consent.

## 2. Record an already-open demo

Use a dedicated test device. Prepare the correct build, locale, state and permissions with the project's approved UI tests (XCUITest, Compose, Maestro or equivalent). Run a deterministic flow during recording. Keep orientation fixed. The helper captures whatever is visible, including other apps. It does not launch, log in, seed data or simulate gestures. Never run it on an unprepared personal screen.

```sh
python3 scripts/capture.py ios screenshot takes/day.png
python3 scripts/capture.py ios record takes/tour.mp4 --seconds 28
python3 scripts/capture.py android record takes/android.mp4 --device emulator-5554 --seconds 28
python3 scripts/capture.py android screenshot takes/calendar.png --device emulator-5554
```

Pass a booted Simulator UDID from `xcrun simctl list devices booted` on macOS or an authorized serial from `adb devices`. With exactly one eligible target the ID is optional. The Android helper temporarily writes a randomized file under /data/local/tmp, pulls it and cleans up that file. Android screenrecord has no sound. Use Simulator for rehearsal. For Apple submission, prefer on-device recording on matching hardware, confirming current requirements in [Apple's capture guide](https://developer.apple.com/documentation/xcode/capturing-screenshots-and-videos-from-devices) and [app preview guidance](https://developer.apple.com/app-store/app-previews/). See [Android capture commands](https://developer.android.com/tools/adb#screenrecord).

## 3. Edit app previews

Run `python3 scripts/video.py takes/plan.json output/en-US/iphone`. All media must be within the plan directory. This example expects at least 23 seconds of verified local footage.

```json
{
  "platform": "apple", "device": "iphone", "locale": "en-US",
  "build": "3.1 (142)", "source_kind": "device", "poster": 2,
  "clips": [
    {"file": "tour.mp4", "start": 1, "duration": 5, "caption": "See your day", "position": "top"},
    {"file": "tour.mp4", "start": 7, "duration": 7, "caption": "Move a task"},
    {"file": "tour.mp4", "start": 15, "duration": 8, "caption": "See the updated schedule"}
  ]
}
```

- Use `device` only after verifying provenance. For rehearsals use `"source_kind":"demo"` to watermark the video and mark it ineligible. Use a separate plan and matching recording for each device, language and platform.
- Choose apple/iphone, apple/ipad or play/phone. Default orientation is portrait. Add `"orientation":"landscape"` for horizontal captures. Use finalized SDR MOV, MP4 or M4V recordings with square pixels. Trim on 1/30-second boundaries. No time compression, gesture synthesis or cropping. If the clip length or orientation check fails, inspect timestamps and capture a longer clean take.
- Caption positions are top or bottom (default). For two short lines insert a JSON newline escape. Use a relative `"font":"brand.ttf"` or OTF font with the right glyph coverage and license. Review shaping, line breaks and legibility in each language.
- Source sound is discarded for privacy. Supply a local `"audio":"mix.wav"` for a licensed stereo mix covering the entire cut. Other supported formats are MP3, M4A, AAC and FLAC. A shorter mix is padded with silence. Without a mix the AAC track is silent, and its measured bitrate usually falls well below target despite a 256 kbps setting. Resolve Apple audio warnings before submission.
- Examine preview.mp4 (or demo-preview.mp4), poster.png, inspection.jpg and qa.json. Review every cut at actual speed, including the first and last frames, with audio on and off. Check for black frames, freezes, poor scaling, missing glyphs, covered actions, misleading edits, protected content and private data. A passing technical check does not imply store acceptance. Keep the plan and checksums.

**Apple.** Use up to three complementary app previews per localization and applicable display size. [Technical specifications](https://developer.apple.com/help/app-store-connect/reference/app-information/app-preview-specifications/) set 15–30 seconds and a 500 MB cap. This preset targets progressive H.264 High Level 4.0 at 30 fps, 11 Mbps within a 10–12 Mbps target, stereo AAC at 48 kHz and 256 kbps. Modern iPhone is 886 × 1920, large iPad is 1200 × 1600, reversed for landscape. Verify other display families separately. Set the actual poster at the recorded time in App Store Connect. Its default is five seconds. The extracted PNG is for review.

**Google Play.** Capture real Android use. The local export preserves the capture aspect ratio. The 1–180 second range is a local preset. [Play guidance](https://support.google.com/googleplay/android-developer/answer/9866151?hl=en) recommends revealing the main experience within ten seconds and keeping at least 80% representative. Muted autoplay can stop at 30 seconds. The main listing uses an ad-free, embeddable, public or unlisted YouTube URL without age restriction. Check rights claims, feature graphic and play-button overlap. Publish only with explicit authorization.

## 4. Optional Apple header and search loops

```sh
python3 scripts/loop.py header art/header.png output/header --seconds 8 --fps 30
python3 scripts/loop.py search art/search.png output/search --seconds 6
python3 scripts/loop.py search art/finished-loop.mov output/search-alternate
```

Start with approved dedicated art at the [specified dimensions](https://developer.apple.com/help/app-store-connect/reference/app-information/creative-assets-specifications). Use a flattened RGB PNG at 3840 × 1646 for header or even dimensions at 3:2 from 1920 × 1280 to 3840 × 2560 for search. Use 5–30 seconds and 30 or 60 fps. A universal still is a different format. The still preset moves soft light at the edges while protecting the central subject. For custom motion supply already seamless, correctly timed SDR MOV, M4V or MP4 footage without flags. The export removes audio. Search stays muted and header can otherwise be unmuted.

Inspect header.mp4 or search.mp4, poster.png and qa.json. The luma check compares the seam with adjoining frames and cannot certify a visually smooth loop. Watch at least three repeats, ensure the opening frame works alone, check the safe area in App Store Connect on each device, and follow [creative best practices](https://developer.apple.com/app-store/asset-best-practices/). Prefer the still if motion harms legibility.

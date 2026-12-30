# Compare listing outcomes

Run `python3 scripts/measure.py DATA.csv NEW_REPORT.json` from the skill directory. In Python, add the scripts directory to the import path and call `measure.analyze(rows)` on an iterable of dictionaries, or `measure.analyze(measure.read_csv(path))`. A file must be UTF-8 or BOM-marked UTF-16, at most 8 MiB. Existing outputs are protected. This is an offline descriptive comparison. Native experiment results and downstream activation remain separate.

## Normalize an authorized export

Use one app, one release context, one attribution rule, one device scope, one acquisition state and one timezone per file. Match source definitions, paid vs organic mix and experiment eligibility. Never include user-level identifiers or credentials. Export exact period totals per arm and segment. Unique counts cannot safely be added across daily reports or overlapping dimensions. Omit suppressed counts by leaving cells blank. Use 0 only for a verified zero.

The following figures are fictional. Replace them before analysis.

```csv
platform,storefront,locale,source,variant,start,end,impressions,downloads,preorders,install_clicks,open_clicks,preregister_clicks,any_clicks
apple,US,en-US,search,control,2026-10-01,2026-10-07,1000,100,0,,,,
apple,US,en-US,search,benefit,2026-10-01,2026-10-07,1000,115,0,,,,
play,US,en-US,search,control,2026-10-01,2026-10-07,1000,,,170,52,0,204
play,US,en-US,search,benefit,2026-10-01,2026-10-07,1000,,,190,45,0,220
```

- Supply the first eight columns on every row. Use two-letter countries, BCP-style language codes, inclusive YYYY-MM-DD dates, stable source labels and integer counts without grouping separators. Use `control` for the comparison baseline. Omit unused metric columns or leave them blank.
- [Apple's metric glossary](https://developer.apple.com/help/app-store-connect-analytics/reference/metrics-definitions) defines the store conversion denominator as unique-device impressions. Enter total downloads including redownloads and preorders counted once. Exclude later fulfillment of a previously counted preorder from downloads. If duplication cannot be resolved, leave the affected count blank. This ratio differs from product page conversion and first-time download rate. The example yields 10% and 11.5%, a difference of 1.5 percentage points or 15% relative.
- [Play's listing analysis](https://support.google.com/googleplay/android-developer/answer/9859173?hl=en) documents a shift in mid-2026, mentioning both June and July. Use the actual export definition. Enter unique listing user impressions and unique users clicking each eligible button. For `any_clicks` supply the platform's distinct people clicking any of those buttons only when available. Never sum click categories or substitute acquisitions. Do not combine legacy conversion metrics with click data. The example has install click rates of 17% and 19%, while any-click CTR is 20.4% and 22%. Successful installs require a separate acquisition report.

## Read the output

1. Inspect `records` by row number, starting at 2. Verify definitions, missing metrics and flags. Counts below 100 impressions or 10 events receive heuristic caution flags. These thresholds are not statistical tests. No denominator means no rate. Missing metrics remain unknown. Percentages use a 0–100 scale.
2. Read `comparisons`. Deltas apply only within the same platform, storefront, locale and source. Compare each variant with the exact-period control and each variant with its previous adjacent equal-length observation. A zero reference rate gives a null relative change. Review row flags even when a difference is shown. No matching control or time window means no corresponding difference.
3. Read `mix_checks` keys in order of store, start, end, variant. This diagnostic compares segment shares of reported impressions across arms and successive windows. Interpret it only for mutually exclusive segments. Missing segments, pooled sources, gaps, overlap or a shift of at least five percentage points merit investigation. A balanced mix does not demonstrate randomization. Never merge store percentages.
4. Record the planned decision metric, actual experiment readout, confidence or uncertainty provided by the store, activation, retention and refund guardrails. If exposure or traffic composition changed materially, treat attribution as unresolved. Leave the control in place when evidence is insufficient.

#!/usr/bin/env python3
"""Describe normalized owner-export counts locally. Never infer a winner or pool cohorts."""
from collections import defaultdict
from datetime import date
from pathlib import Path
import argparse
import csv
import io
import json
import re
import sys

BASE = "platform storefront locale source variant start end impressions".split()
APPLE = ("downloads", "preorders")
PLAY = ("install_clicks", "open_clicks", "preregister_clicks", "any_clicks")
ALLOWED = set(BASE + list(APPLE + PLAY))
LIMIT = 8 * 1024**2

def read_csv(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise ValueError("Use a local regular CSV.")
    with path.open("rb") as f:
        data = f.read(LIMIT+1)
    if len(data) > LIMIT:
        raise ValueError("Split inputs over 8 MiB into separate cohorts.")
    encoding = "utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    records = csv.DictReader(io.StringIO(data.decode(encoding), newline=""), strict=True)
    header = records.fieldnames or []
    if len(set(header)) != len(header) or not set(BASE) <= set(header) <= ALLOWED:
        raise ValueError("Check normalized CSV headers against references/measure.md.")
    yield from records

def count(raw, line, field):
    if not raw:
        return None
    if not re.fullmatch(r"[0-9]{1,16}", raw):
        raise ValueError(f"Row {line} needs a nonnegative integer or blank for {field}.")
    return int(raw)

def normalize(raw, line):
    if not isinstance(raw,dict) or not set(BASE) <= set(raw) <= ALLOWED:
        raise ValueError(f"Row {line} has missing or unknown columns.")
    if any(v is None for v in raw.values()):
        raise ValueError(f"Row {line} has missing columns. Use explicit blank cells for unknowns.")
    d = {k: str(raw.get(k,"")).strip() for k in ALLOWED}
    for k in BASE[:-1]:
        if not d[k] or len(d[k]) > 100 or re.search(r"[@\x00-\x1f]|https?://|(?:sk|pk)_(?:live|test)|ghp_|AIza", d[k], re.I):
            raise ValueError(f"Row {line} needs a short, nonpersonal {k}.")
    platform = d["platform"].lower()
    if platform not in ("apple", "play") or not re.fullmatch(r"[A-Za-z]{2}", d["storefront"]):
        raise ValueError(f"Row {line} needs apple or play and a two-letter storefront.")
    if not re.fullmatch(r"[A-Za-z]{2,3}(?:[-_][A-Za-z0-9]{2,8}){0,3}", d["locale"]):
        raise ValueError(f"Row {line} needs one locale.")
    try:
        start, end = [date.fromisoformat(d[k]) for k in ("start","end")]
        if start > end or str(start) != d["start"] or str(end) != d["end"]:
            raise ValueError
    except ValueError:
        raise ValueError(f"Row {line} needs an ordered ISO YYYY-MM-DD date range.") from None
    keys, other = (APPLE, PLAY) if platform == "apple" else (PLAY, APPLE)
    if any(d[k] for k in other):
        raise ValueError(f"Row {line} mixes store-specific metrics. Leave unrelated columns blank.")
    counts = {k: count(d[k], line, k) for k in keys}
    n = count(d["impressions"], line, "impressions")
    flags, rates = [], {}
    if n is None:
        flags.append("missing_denominator")
    elif n == 0:
        flags.append("zero_denominator")
    elif n < 100:
        flags.append("small_denominator")
    if platform == "apple":
        total = sum(counts.values()) if None not in counts.values() else None
        if total is None:
            flags.append("missing_downloads_or_preorders")
        if total is not None and n is not None and total > n:
            flags.append("verify_event_count_and_unique_device_scope")
        numerators = {"store_conversion":total}
    else:
        if start < date(2026,8,1):
            flags.append("confirm_click_definition_on_legacy_or_transition_export")
        if all(v is None for v in counts.values()):
            flags.append("missing_click_counts")
        numerators = {k:v for k,v in counts.items() if v is not None}
        if n is not None and any(v > n for v in numerators.values()):
            raise ValueError(f"Row {line} has more unique users clicking than viewing. Reconcile the scope.")
        union = counts["any_clicks"]
        separate = [counts[k] for k in PLAY[:3] if counts[k] is not None]
        if union is not None and (union < max(separate, default=0) or (len(separate)==3 and union > sum(separate))):
            raise ValueError(f"Row {line} has inconsistent deduplicated click counts.")
    for key, value in numerators.items():
        rates[key] = 100*value/n if n and value is not None else None
        if value is not None and value < 10:
            flags.append("few_events_" + key)
    return {"row":line, "platform":platform, "storefront":d["storefront"].upper(),
            "locale":d["locale"].replace("_","-").lower(), "source":d["source"].casefold(),
            "variant":d["variant"].casefold(), "start":str(start), "end":str(end),
            "days":(end-start).days+1, "impressions":n, "counts":counts,
            "rates_pct":rates, "flags":flags}

def analyze(rows):
    records, comparisons, distributions = [], [], []
    periods, arms, mixes = defaultdict(list), defaultdict(dict), defaultdict(dict)
    def compare(before, after, kind):
        left, right = before["rates_pct"], after["rates_pct"]
        diff = {}
        flags = set(before["flags"] + after["flags"])
        if left.keys() != right.keys():
            flags.add("different_available_metrics")
        for key, value in right.items():
            ref = left.get(key)
            if value is None or ref is None:
                continue
            diff[key] = {"percentage_points":round(value-ref,6),
                         "relative_pct":round(100*(value-ref)/ref,6) if ref else None}
        if not diff:
            flags.add("no_comparable_rates")
        comparisons.append({"kind":kind, "reference_row":before["row"], "row":after["row"],
                            "delta":diff, "flags":sorted(flags)})
    for i, raw in enumerate(rows, 2):
        r = normalize(raw,i)
        segment = (r["platform"], r["storefront"],r["locale"],r["source"])
        interval = (r["start"],r["end"])
        arm = r["variant"]
        group = arms[segment + interval]
        if arm in group:
            raise ValueError(f"Duplicate scope at rows {group[arm]['row']} and {i}. Use one aggregate per scope.")
        group[arm] = r
        periods[segment + (arm,)].append(r)
        mixes[(r["platform"],)+interval+(arm,)][segment[1:]] = r["impressions"]
        records.append(r)
    if not records:
        raise ValueError("No observations.")
    for series in periods.values():
        series.sort(key=lambda r:r["start"])
        latest = None
        for r in series:
            if latest and r["start"] <= latest["end"]:
                for item in (latest,r):
                    if "overlapping_periods" not in item["flags"]:
                        item["flags"].append("overlapping_periods")
            if not latest or latest["end"] < r["end"]:
                latest = r
    for group in arms.values():
        for arm,r in group.items():
            if arm != "control" and "control" not in group:
                r["flags"].append("no_same_period_segment_control")
    for group in arms.values():
        if "control" in group:
            for arm,r in group.items():
                if arm != "control":
                    compare(group["control"], r, "same_period_descriptive")
    for series in periods.values():
        for a,b in zip(series,series[1:]):
            if a["days"] != b["days"]:
                b["flags"].append("unequal_period_lengths")
            elif (date.fromisoformat(b["start"])-date.fromisoformat(a["end"])).days != 1:
                b["flags"].append("period_gap_or_overlap")
            else:
                compare(a,b,"adjacent_period_descriptive")
    def mix(a,b):
        x,y = mixes[a],mixes[b]
        flags = []
        peak = None
        if set(x) != set(y):
            flags.append("mismatched_segments")
        elif any(s.casefold() in {"unknown","all","total","mixed","other"} for k in x for s in k[2:]):
            flags.append("aggregate_or_unknown_source")
        elif None in x.values() or None in y.values() or not sum(x.values()) or not sum(y.values()):
            flags.append("incomplete_mix")
        elif len(x)>1:
            nx,ny = sum(x.values()),sum(y.values())
            peak = round(max(abs(x[k]/nx - y[k]/ny) for k in x)*100,6)
            if peak>=5:
                flags.append("segment_mix_shift")
        if peak is not None or flags:
            distributions.append({"reference":list(a),"comparison":list(b),
                                  "largest_share_shift_pp":peak,"flags":flags})
    timelines = defaultdict(list)
    for key in sorted(mixes):
        store,start,end,arm = key
        ref = (store,start,end,"control")
        if arm != "control" and ref in mixes:
            mix(ref,key)
        timelines[store,arm].append(key)
    for keys in timelines.values():
        for a,b in zip(keys,keys[1:]):
            if a[2] < b[1]:
                mix(a,b)
    for r in records:
        r["rates_pct"] = {k:round(v,6) if v is not None else None for k,v in r["rates_pct"].items()}
    return {"scope":"Descriptive observations only. No pooling, significance, winner or causal attribution.",
            "units":{"apple":"(Downloads incl. redownloads + preorders counted once) / unique device impressions",
                     "play":"Unique users clicking each action / unique listing users. any_clicks requires a deduplicated union. Clicks do not establish installs."},
            "records":records, "comparisons":comparisons, "mix_checks":distributions}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    try:
        report=analyze(read_csv(args.csv))
        args.out.parent.mkdir(parents=True,exist_ok=True)
        with args.out.open("x",encoding="utf-8") as f:
            json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
            f.write("\n")
        print(json.dumps({k:len(report[k]) for k in ("records","comparisons","mix_checks")}))
        return 0
    except (csv.Error,ValueError,OSError) as exc:
        print(f"measure: {exc}",file=sys.stderr)
        return 2
if __name__ == "__main__":
    sys.exit(main())

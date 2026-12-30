#!/usr/bin/env python3
"""Local iOS / Play listing preflight. No credentials or network access required."""
import argparse
from collections import Counter
import json
import ipaddress
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import urlsplit

FIELDS = {
    "apple": {"name": 30, "subtitle": 30, "keywords": 100, "promotional_text": 170,
              "description": 4000, "whats_new": 4000, "support_url": None, "privacy_url": None,
              "marketing_url": None, "primary_category": None, "secondary_category": None},
    "play": {"title": 30, "short_description": 80, "full_description": 4000, "category": None,
             "tags": 5, "contact_email": None, "privacy_url": None, "video_url": None},
}
REQUIRED = {
    "apple": {"name", "description", "keywords", "support_url", "privacy_url", "primary_category"},
    "play": {"title", "short_description", "full_description", "category", "contact_email", "privacy_url"},
}
REVIEW = {
    "apple": ["App ID, app owner, platform, SKU, build, release type, countries, primary language and price",
              "Category match, generated tags if available, age rating, content rights, copyright and regional requirements",
              "Privacy, SDKs, account deletion where applicable, export compliance, review contact and sign-in access",
              "Live support contact, accessible privacy page, purchase disclosures, media and screenshot device coverage"],
    "play": ["Package, owner, track, availability, default language, pricing and eligibility",
             "Category and tags from console, public support email, working privacy page and any deletion link",
             "App access, ads, SDKs, Data safety, rating, audience, permissions and applicable declarations",
             "Purchase disclosures, icon, feature graphic, form-factor captures and any video settings"],
}
PLACEHOLDER = re.compile(r'(?i)\b(?:todo|tbd|fixme|lorem ipsum|placeholder|yourapp|changeme|localhost)\b|\bexample\.(?:org|com|net)\b|\.(?:test|invalid|example)\b|\{\{.+?\}\}|\[(?:insert|your|replace)\b')
CLAIM = re.compile(r'(?i)#\s*1\b|\b(?:guaranteed|unlimited|best|top[- ]rated|number one|world.s first|100% secure|award[- ]winning|million downloads|five stars)\b|\b\d[\d.,]*[km]?\+?\s+(?:users|ratings|downloads)\b|\b\d+(?:\.\d)?\s*stars?\b|\b100\s*%')
PROMO = re.compile(r'(?i)(?:[$€£¥₹]\s*\d|\b(?:free|discount|sale|cash back|limited time)\b|\b\d+%\s*off\b|\b(?:download|install|try|play) now\b)')
NOISY = re.compile(r'[\U0001f300-\U0001faff\u2600-\u27bf]|[!?*#~]{2,}|[\r\n]|[:;][-]?[()DP]')
SECRET = re.compile(r'(?i)(?:[?&](?:access_token|api[-_]?key|signature|password|token)=|-----BEGIN [^\n]{0,50}PRIVATE KEY-----|\bBearer\s+[A-Za-z0-9_\-\.]{12,})')

def tokens(text):
    return re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", text).casefold())

def public_host(host):
    try:
        return ipaddress.ip_address(host).is_global
    except ValueError:
        pass
    try:
        ascii_host = host.rstrip(".").encode("idna").decode("ascii")
    except UnicodeError:
        return False
    return (0 < len(ascii_host) <= 253 and "." in ascii_host and not ascii_host.split(".")[-1].isdigit()
            and all(re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", label)
                    for label in ascii_host.split(".")))

def check_url(field, value, errors, warnings):
    try:
        parsed = urlsplit(value)
        host = parsed.hostname or ""
        valid = (parsed.scheme in ("http", "https") and public_host(host) and parsed.username is None
                 and not re.search(r"[\s\\]", value) and parsed.port != 0)
    except ValueError:
        valid = False
    if not valid:
        errors.append(field + " needs a complete public http(s) URL without credentials.")
        return
    if parsed.scheme != "https":
        warnings.append(field + " uses HTTP. Prefer HTTPS.")
    if field == "play.privacy_url" and parsed.path.lower().endswith(".pdf"):
        errors.append("play.privacy_url must link to a public policy page, not a PDF.")
    if field == "play.video_url":
        watch = host in {"www.youtube.com", "youtube.com", "m.youtube.com"} and parsed.path == "/watch" and re.fullmatch(r"v=[\w-]+", parsed.query)
        short = host == "youtu.be" and re.fullmatch(r"/[\w-]+", parsed.path) and not parsed.query
        if not (watch or short) or parsed.fragment:
            errors.append("Use a clean YouTube watch?v=ID or youtu.be/ID link, without extra parameters.")

def check_keywords(values, errors, warnings, locale):
    raw = values.get("keywords", "")
    if not raw:
        return
    phrases = [p.strip() for p in raw.split(",")]
    if any(len(p) < 3 for p in phrases):
        errors.append("apple.keywords has an empty or short term. Use 3+ characters per phrase per the version reference. Verify exceptions in the live locale.")
    if any(c in raw for c in "，、；;\n\r") or re.search(r"\s,|,\s", raw):
        warnings.append("Use ASCII commas without adjacent spaces. Spaces within phrases are valid.")
    counts = Counter(tokens(raw))
    used = set(tokens(" ".join(values.get(k, "") for k in ("name", "subtitle", "primary_category", "secondary_category"))))
    overlaps = sorted(set(counts).intersection(used))
    repeats = sorted(w for w,freq in counts.items() if freq > 1)
    if overlaps:
        warnings.append("apple.keywords repeats name, subtitle or category terms: " + ", ".join(overlaps))
    if repeats:
        warnings.append("Repeated keyword words: " + ", ".join(repeats))
    if locale.split("-")[0].lower() != "en":
        return
    likely_plurals = sorted(w for w in counts if len(w) > 3 and (w+"s" in (used | counts.keys())
                            or (w.endswith("s") and w[:-1] in (used | counts.keys()))))
    if likely_plurals:
        warnings.append("Review possible singular/plural duplicates: " + ", ".join(likely_plurals))
    if set(counts) & {"app", "game", "the", "and", "for"}:
        warnings.append("Review generic or filler keyword words in context.")

def audit(plan):
    """Return a JSON-serializable report and allowlisted fields for local export."""
    if not isinstance(plan, dict) or not any(store in plan for store in FIELDS):
        raise ValueError("Expected an object with apple and/or play objects.")
    locale = plan.get("locale", "")
    if not isinstance(locale, str) or not re.fullmatch(r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8}){0,3}", locale):
        raise ValueError("Use a locale such as en-US or zh-Hans. Check each store's supported list.")
    errors, warnings, missing, review, metrics, copies = [], [], [], {}, {}, {}
    report = {"locale": locale, "errors": errors, "warnings": warnings, "missing": missing,
              "manual_review": review, "fields": metrics, "published": False}
    for key in ("brand", "build"):
        v = plan.get(key)
        if not v:
            missing.append(key)
        elif not isinstance(v, str) or not v.strip() or SECRET.search(v):
            errors.append(f"{key} needs a nonempty public identifier string.")
        else:
            report[key] = v
    for store, rules in FIELDS.items():
        if store not in plan:
            continue
        source = plan[store]
        if not isinstance(source, dict):
            raise ValueError(f"{store} must be an object.")
        entries = copies[store] = {}
        review[store] = list(REVIEW[store])
        unknown = len(set(source) - rules.keys())
        if unknown:
            warnings.append(f"{store} has {unknown} unrecognized field(s). Only listed fields are audited and exported.")
        required = REQUIRED[store].copy()
        if store == "apple":
            first = plan.get("first_release")
            if first is False:
                required.add("whats_new")
            elif first is True and source.get("whats_new"):
                errors.append("apple.whats_new is unavailable on a first release.")
            elif first is None:
                review[store].append("Specify first_release. What's New applies only to updates and is required then.")
            elif type(first) is not bool:
                errors.append("first_release must be a JSON boolean.")
        for name, limit in rules.items():
            field = f"{store}.{name}"
            value = source.get(name)
            if value is None or (isinstance(value, str) and not value.strip()) or (name=="tags" and value==[]):
                if name in required:
                    missing.append(field)
                if name in ("subtitle", "tags"):
                    warnings.append(field + " is unused. Consider an accurate option.")
                continue
            if name == "tags":
                if not isinstance(value, list) or not all(isinstance(v,str) and v.strip() and not re.search(r"[\r\n]", v) for v in value):
                    errors.append("play.tags needs an array of nonempty single-line strings.")
                    continue
                count, unit = len(value), "tags"
                if len({v.strip().casefold() for v in value}) != count:
                    warnings.append("Duplicate Play tags. Choose distinct approved labels.")
                value = "\n".join(value)
            elif not isinstance(value, str):
                errors.append(f"{field} must be a string.")
                continue
            elif name == "keywords":
                count, unit = len(value.encode("utf-8")), "UTF-8 bytes"
            else:
                count, unit = len(value), "characters"
            metrics[field] = {"count": count, "unit": unit, "max": limit,
                              "characters": len(value), "utf8_bytes": len(value.encode("utf-8"))}
            if limit is not None and count > limit:
                errors.append(f"{field} has {count} {unit}, limit {limit}.")
            if SECRET.search(value) or re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", value):
                errors.append(field + " contains credential-like data or invalid controls. Remove and review.")
                continue
            entries[name] = value
            if value != value.strip():
                warnings.append(field + " includes leading or trailing whitespace.")
            if PLACEHOLDER.search(value):
                warnings.append(field + " may contain a placeholder. Replace or confirm.")
            if name.endswith("_url"):
                check_url(field, value, errors, warnings)
                continue
            if name == "contact_email":
                if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@.]+", value) or not public_host(value.rsplit("@", 1)[1]):
                    errors.append("Check play.contact_email format.")
                continue
            if name == "name" and len(value.strip()) < 2:
                errors.append("Apple app name needs at least two characters.")
            if CLAIM.search(value):
                warnings.append(field + " contains an absolute, rank or performance claim. Remove prohibited wording and substantiate the rest.")
            if name in ("name","title","subtitle","short_description","keywords") and PROMO.search(value):
                warnings.append(field + " may contain a price, promotion or call to action. Check store policy and context.")
            if name in ("title","name","subtitle","short_description") and NOISY.search(value):
                warnings.append(field + " may include emoji, line breaks or repeated symbols. Clean up before review.")
            if name == "title" and value.isupper():
                warnings.append("Play title uses all caps. Keep only if required by the actual brand.")
            if field == "apple.description" and re.search(r"</?[a-zA-Z][^>]*>", value):
                errors.append("Apple description must be plain text. Remove HTML.")
        if store == "apple":
            check_keywords(entries, errors, warnings, locale)
            if set(tokens(entries.get("name",""))) & set(tokens(entries.get("subtitle",""))):
                warnings.append("Apple subtitle repeats words in the name. Check if it adds a distinct benefit.")
        elif entries.get("title") and entries["title"].casefold() == entries.get("short_description","").casefold():
            warnings.append("Play short description repeats the title.")
    report["status"] = "invalid" if errors else "incomplete" if missing else "review_required"
    return report, copies

def run(plan, out, strict=False):
    report, copies = audit(plan)
    out = Path(out)
    if out.is_symlink() or (out.exists() and (not out.is_dir() or any(out.iterdir()))):
        raise ValueError("Choose a new or empty output directory to avoid mixing listing versions.")
    out.mkdir(parents=True, exist_ok=True)
    (out / "audit.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    if not report["errors"]:
        for store, fields in copies.items():
            (out / store).mkdir()
            for key, value in fields.items():
                (out / store / (key + ".txt")).write_bytes(value.encode("utf-8"))
    code = 2 if report["errors"] else 1 if strict and (report["missing"] or report["warnings"]) else 0
    return report, code

def unique_fields(pairs):
    value = dict(pairs)
    if len(value) != len(pairs):
        raise ValueError("Duplicate JSON keys. Resolve the conflicting values before export.")
    return value

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--strict", action="store_true", help="Also fail on warnings or missing fields.")
    args = parser.parse_args()
    try:
        report, code = run(json.loads(args.plan.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_fields), args.out, args.strict)
        print(json.dumps({k: report[k] for k in ("status","errors","warnings","missing")},ensure_ascii=False))
        return code
    except (OSError, ValueError, RecursionError) as exc:
        print(f"listing: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    sys.exit(main())

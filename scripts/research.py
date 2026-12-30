#!/usr/bin/env python3
"""Summarize private market evidence within one store, country and locale. Never estimate rank."""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
import csv
from datetime import date, datetime, timezone
import io
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import stat
import sys
import unicodedata
from urllib.request import build_opener, HTTPRedirectHandler
from urllib.parse import urlencode

BASE="kind store country locale source as_of".split()
FIELDS=BASE+" term fit proof app_id title subtitle metric value scale start".split()
MAX_BYTES=8*1024**2

def norm(s):
    return " ".join(unicodedata.normalize("NFC",s).casefold().split())

def safe(s):
    if len(s)>200 or any(ord(c)<32 for c in s) or re.search(r"@|https?://|(?:sk|pk)_(?:live|test)|ghp_|AIza",s,re.I):
        raise ValueError("Remove links, identifiers, credentials, control characters or very long fields.")
    return s.strip()

def scope(store,country,locale):
    if store not in ("apple","play") or not re.fullmatch(r"[A-Za-z]{2}",country) or not re.fullmatch(r"[A-Za-z]{2,3}(?:[-_][A-Za-z0-9]{2,8}){0,3}",locale):
        raise ValueError("Use apple or play, a two-letter country and a single locale such as en-US.")
    return store,country.upper(),locale.replace("_","-").lower()

def read_rows(files):
    total=0
    for j,path in enumerate(files,1):
        p=Path(path)
        if p.is_symlink() or not stat.S_ISREG(p.stat().st_mode):
            raise ValueError("Provide local regular CSV files.")
        with p.open("rb") as f: b=f.read(MAX_BYTES-total+1)
        total+=len(b)
        if total>MAX_BYTES: raise ValueError("Split CSVs into smaller batches, maximum 8 MiB per run.")
        raw=b.decode("utf-16" if b[:2] in (b"\xff\xfe",b"\xfe\xff") else "utf-8-sig")
        records=csv.DictReader(io.StringIO(raw,newline=""),strict=True)
        h=records.fieldnames or []
        if not set(BASE)<=set(h) or not set(h)<=set(FIELDS) or len(set(h))!=len(h):
            raise ValueError(f"Input {j} needs the normalized CSV headers in references/research.md.")
        for row in records:
            if None in row or None in row.values(): raise ValueError(f"Input {j} line {records.line_num} has extra or missing fields.")
            yield f"{j}:{records.line_num}",{k:row.get(k,"").strip() for k in FIELDS}

def parse_date(s):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",s): raise ValueError("Dates must be YYYY-MM-DD.")
    try: return date.fromisoformat(s)
    except ValueError: raise ValueError('Check evidence dates and --today.') from None

def analyze(files,store,country,locale,today=None):
    target=scope(store,country,locale)
    now=parse_date(today) if today else datetime.now(timezone.utc).date()
    terms=defaultdict(list)
    competitors=defaultdict(list)
    stats=Counter()
    for ref,row in read_rows(files):
        stats["rows"]+=1
        if stats["rows"]>30000: raise ValueError("Split inputs above 30,000 rows.")
        try:
            if scope(row["store"].lower(),row["country"],row["locale"])!=target:
                stats["outside_market"]+=1
                continue
            row={k:safe(v) for k,v in row.items()}
            if not row["source"]: raise ValueError()
            end=parse_date(row["as_of"])
            if end>now or (row["start"] and parse_date(row["start"])>end): raise ValueError()
            obs=dict(source=row["source"],as_of=row["as_of"],age_days=(now-end).days,input_line=ref)
            if row["kind"]=="competitor":
                if any(row[k] for k in ("term","metric","value","scale","fit","proof","start")): raise ValueError()
                if not row["title"] or not re.fullmatch(r"[\w.-]{1,120}",row["app_id"]): raise ValueError()
                competitors[row["app_id"]].append(dict(obs,title=row["title"],subtitle=row["subtitle"]))
                continue
            if row["kind"]!="term" or not row["term"] or row["app_id"] or row["title"] or row["subtitle"]: raise ValueError()
            if re.search(r"\d{7,}",row["term"]): raise ValueError()
            fit=row["fit"] or "unknown"
            if fit not in ("core","adjacent","unknown","exclude"): raise ValueError()
            if row["proof"] and not re.fullmatch(r"[\w.-]{1,60}",row["proof"]): raise ValueError()
            if any(row[k] for k in ("metric","value","scale")):
                if not row["scale"] or not row["metric"] or not re.fullmatch(r"\d{1,16}(?:\.\d{1,10})?",row["value"]): raise ValueError()
                obs.update(metric=row["metric"],value=row["value"],scale=row["scale"],start=row["start"] or None)
            elif row["start"]: raise ValueError()
            terms[norm(row["term"])].append(dict(obs,term=row["term"],fit=fit,proof=row["proof"] or None))
        except ValueError:
            raise ValueError(f"Invalid evidence at input:line {ref}. Check scope, dates, source, row kind, proof, metric triplet and privacy.") from None
    if not (terms or competitors): raise ValueError("No evidence for this exact store, country and locale.")
    if len(competitors)>250 or len(terms)>5000: raise ValueError("Limit one market to 250 competing apps and 5,000 terms per run.")
    panel={}
    for app_id,rows in sorted(competitors.items()):
        last=max(r["as_of"] for r in rows)
        current=[r for r in rows if r["as_of"]==last]
        if len({(r["title"],r["subtitle"]) for r in current})!=1:
            raise ValueError("Resolve conflicting same-day competitor snapshots before comparing.")
        panel[app_id]=current[0]
        stats["older_or_duplicate_snapshots"]+=len(rows)-1
    # Token windows only. Do not count repetitions in one app as independent apps.
    token=lambda s: re.findall(r"\w+",norm(s))
    words={i:(token(p["title"]),token(p["subtitle"])) for i,p in panel.items()}
    selections={"shortlist":[],"needs_review":[],"excluded":[]}
    for q,rows in sorted(terms.items()):
        labels={r["fit"] for r in rows}-{"unknown"}
        proof=sorted({r["proof"] for r in rows if r["proof"] and r["fit"] in ("core","adjacent")})
        fit="exclude" if "exclude" in labels else next(iter(labels)) if len(labels)==1 else "conflict" if labels else "unknown"
        key="excluded" if fit=="exclude" else "shortlist" if fit in ("core","adjacent") and proof else "needs_review"
        t=token(q)
        matches=[i for i,fields in words.items() if t and any(any(x[j:j+len(t)]==t for j in range(len(x)-len(t)+1)) for x in fields)]
        selections[key].append(dict(term=rows[0]["term"],fit=fit,proof=proof,matching_app_ids=matches,
            has_reported_metric=any("metric" in r for r in rows),observations=rows))
    selections["shortlist"].sort(key=lambda x:(x["fit"]!="core",norm(x["term"])))
    return dict(schema="aso-market/1",store=store,country=target[1],locale=locale,reference_date=now.isoformat(),
                coverage=dict(stats),competitors=panel,**selections,
                notes=["Order reflects declared fit then alphabetical order. Proof references require manual verification.",
                       "Each observation retains its source, scale and time. No volume, uplift or rank is inferred.",
                       "Word-window matches can miss morphology and unsegmented scripts. Zero matches do not indicate low competition."])

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

def lookup_apple(app_id,country):
    """Optional single public catalog check. Return no artwork, app media, description or developer information."""
    if not re.fullmatch(r"[1-9][0-9]{0,14}",app_id) or not re.fullmatch("[A-Za-z]{2}",country): raise ValueError("Invalid Apple ID or country.")
    query=urlencode(dict(id=app_id,country=country.upper(),entity="software"))
    with build_opener(NoRedirect()).open("https://itunes.apple.com/lookup?"+query,timeout=12) as response:
        data=response.read(2**20+1)
    if len(data)>2**20: raise ValueError("Catalog response exceeded 1 MiB.")
    obj=json.loads(data)
    if not isinstance(obj,dict) or not isinstance(obj.get("results"),list): raise ValueError("Unexpected catalog response.")
    matches=[r for r in obj["results"] if isinstance(r,dict) and str(r.get("trackId"))==app_id and r.get("kind") in ("software","software-package") and isinstance(r.get("trackName"),str)]
    if len(matches)!=1: raise ValueError("No unique software record for that ID and country.")
    return dict(source="Apple public software lookup",country=country.upper(),app_id=app_id,title=safe(matches[0]["trackName"]),
                as_of=datetime.now(timezone.utc).date().isoformat(),locale=None,note="Confirm language against the product page before using in a local market panel.")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv",nargs="*",type=Path)
    p.add_argument("--store",required=True,choices=["apple","play"])
    p.add_argument("--country",required=True)
    p.add_argument("--locale")
    p.add_argument("--today",help="Explicit analysis date, YYYY-MM-DD")
    p.add_argument("--lookup",help="Explicitly request one public Apple app ID online, separate from CSV mode")
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    try:
        if a.lookup is not None:
            if a.csv or a.store!="apple" or a.today or a.locale: p.error("Lookup takes only --store apple --country XX --lookup ID and optional --out.")
            result=lookup_apple(a.lookup,a.country)
        elif a.csv and a.locale: result=analyze(a.csv,a.store,a.country,a.locale,a.today)
        else: p.error("Supply normalized CSV files and --locale, or use separate Apple lookup mode.")
        payload=json.dumps(result,ensure_ascii=False,indent=2)+"\n"
        if a.out:
            with os.fdopen(os.open(a.out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"w",encoding="utf-8") as f: f.write(payload)
        else: sys.stdout.write(payload)
    except (csv.Error,UnicodeError,json.JSONDecodeError,RecursionError): p.error("Invalid CSV or catalog response.")
    except ValueError as e: p.error(str(e))
    except (OSError,HTTPException): p.error("Input, output or online lookup unavailable. Check paths and use a fresh output name or offline evidence.")
if __name__=="__main__": main()

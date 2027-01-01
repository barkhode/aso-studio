#!/usr/bin/env python3
"""Create three art directions, an editable proof and measured local review."""
import argparse
from collections import Counter
import hashlib
import html
import json
import os
from pathlib import Path
import re
import shutil
import struct
import sys

if __package__:
    from . import artboard, creative, critique, direction, proof, listing
else:
    import artboard, creative, critique, direction, proof, listing

check = creative.check


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=listing.unique_fields)


def save(path, content):
    path.write_text(json.dumps(content, indent=2, ensure_ascii=False, allow_nan=False)+"\n", encoding="utf-8")


def validate(plan):
    store, device, shots = plan["platform"], plan["device"], plan["shots"]
    apple = store == "apple"
    check(store in ("apple", "play"), "Use apple or play")
    check(device in (("iphone","ipad","duo-inner","duo-outer") if apple else ("phone","tablet")),
          "Device must match platform")
    check(plan['source_kind'] in ('device','demo'), "Choose device or demo")
    check(isinstance(plan['build'], str) and plan["build"].strip(), "Build required")
    check(re.fullmatch(r'[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8}){0,4}',plan["locale"]), "Invalid locale")
    check(isinstance(shots,list) and 6 <= len(shots) <= (10 if apple else 8),
          "Use 6–10 panels on Apple or 6–8 on Play. Use creative for shorter sets.")
    check(plan.get('orientation','portrait') in ('portrait','landscape'), "Invalid orientation")
    artboard.safe_text(plan['brand']['name'],65)
    for shot in shots:
        artboard.safe_text(shot['headline'])
        artboard.safe_text(shot['file'],512)
        check(set(shot.get("treatments",{})) <= direction.LIBRARY.keys(), "Invalid treatment")
    check(set(plan.get('styles',{})) <= direction.LIBRARY.keys(), "Invalid style")
    check(set(plan.get('art',{})) <= ({'header','search','universal'} if apple else {'feature'}),
          "Placement must match platform")
    return creative.SCREENS[device][::-1 if plan.get("orientation")=="landscape" else 1]


def cards_for(plan, samples=None):
    cards = direction.recommend(plan, samples)
    for card in cards:
        style = plan.get("styles",{}).get(card["id"],{})
        if "name" in style:
            artboard.safe_text(style["name"],48)
            card["name"] = style["name"]
        if style.get("artwork"):
            rights=style.get("rights")
            artboard.safe_text(rights,512)
            check(not critique.EMPTY.fullmatch(rights.strip()) and not listing.PLACEHOLDER.search(rights), "Describe artwork usage rights")
        if "palette" in style:
            check(set(style['palette'])==set(card['palette']),"Specify bg, ink, accent, secondary")
            card["palette"] = {k:creative.color(c) for k,c in style['palette'].items()}
        if "font" in plan:
            card["type"] = plan["font"]
    return cards


# Sample actual decoded UI in a tiny temporary canvas, never the added artwork.
SAMPLE = """async uri => {
 const im = new Image(); im.src = uri; await im.decode();
 const c=document.createElement('canvas'); c.width=48; c.height=84;
 const g=c.getContext('2d'); g.drawImage(im,0,0,48,84);
 const data=g.getImageData(0,0,48,84).data; const colors={};
 for(let i=0;i<data.length;i+=4){
   if(data[i+3]<245)continue;
   const hex='#'+[data[i],data[i+1],data[i+2]].map(n=>n.toString(16).padStart(2,'0')).join('');
   colors[hex]=(colors[hex]||0)+1
 }
 return [[im.naturalWidth,im.naturalHeight],Object.entries(colors).sort((a,b)=>b[1]-a[1]).slice(0,24)]
}"""

FIT = """async () => {
 await Promise.all(Array.from(document.images,im=>im.decode())); await document.fonts.ready;
 const h=document.querySelector('h1'), lines=Array.from(h.children);
 const fits=()=>lines.every(l=>l.scrollWidth<=l.clientWidth+1) &&
      lines.reduce((n,l)=>n+l.offsetHeight,0)<=h.clientHeight;
 let n=parseFloat(getComputedStyle(h).fontSize);
 while(n>14 && !fits()){n-=2;h.style.fontSize=n+'px'}
 const ui=document.querySelector('#ui').getBoundingClientRect();
 const overlaps=b=>b.left<ui.right-1 && b.right>ui.left+1 && b.top<ui.bottom-1 && b.bottom>ui.top+1;
 const outside=b=>b.left<-.5||b.right>innerWidth+.5||b.top<-.5||b.bottom>innerHeight+.5;
 let clipped=!fits() || outside(ui);
 for(const el of [...lines,...document.querySelectorAll('header')]){
   const b=el.getBoundingClientRect();clipped=clipped||overlaps(b)||outside(b)||el.scrollWidth>el.clientWidth+1;
 }
 return {clipped,font_ratio:n/innerWidth,font_px:n,headline_fraction:lines.reduce((s,l)=>s+l.offsetHeight,0)/innerHeight}
}"""


def measured(page, plan, card, i, shot, uri, bounds, dims, art, fixes, digest):
    body, metrics = artboard.artboard(plan,card,i,shot,uri,bounds,dims,art,fixes)
    page.set_viewport_size(dict(zip(("width","height"),dims)))
    page.set_content(body)
    stats = page.evaluate(FIT)
    if plan['platform']=="play":
        stats["clipped"] |= stats["headline_fraction"] > .20
    return dict(**metrics, **stats, file=digest, headline=shot['headline'],
                alt=shot.get("alt",""), copy=shot.get("label",""),
                evidence=shot.get("evidence",""), verified=shot.get("verified") is True,
                repairs=sorted(fixes))


def output_png(page, path, dims, store):
    raw = page.screenshot(type='png',omit_background=False)
    check(struct.unpack(">II",raw[16:24])==dims and raw[25]==2, "Expected opaque RGB PNG")
    check(store=="apple" or len(raw)<=8000000,"Reduce noise or size in the Play artwork")
    path.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def placement(page, plan, card, root, folder, hashes, art):
    files = {}
    p = card['palette']
    for key, settings in plan.get('art',{}).items():
        spec = dict(settings)
        spec.setdefault("flat",True)
        W,H,x,y,w,h = creative.ART[key]
        # Use a common, calm art field behind the logo or the product proof.
        if art and not spec.get("backdrop"):
            spec['backdrop'] = plan['styles'][card['id']]['artwork']
        if spec.get("backdrop"):
            spec["flat"]=False
        content = creative.banner(root,key,spec,(p["bg"],p["ink"],p["accent"],p["secondary"]),hashes)
        page.set_viewport_size({'width':W,'height':H})
        page.set_content(creative.wrap(content,plan["locale"],"Arial",plan['source_kind']=="demo"))
        page.evaluate("""async()=>{for(const el of document.images){await el.decode();
          const [x,y]=(el.dataset.crop||'0,0').split(',').map(Number);
          if(x>el.naturalWidth || y>el.naturalHeight)throw Error("Crop outside source")}}""")
        files[key] = dict(sha256=output_png(page,folder/(key+".png"),(W,H),plan["platform"]),
                          guide=[x,y,w,h],alt=spec.get("alt",""))
    return files


def contact(page, folder, card, dims, count):
    w=288
    h=round(w*dims[1]/dims[0])
    page.set_viewport_size({"width":3*(w+10)+10,"height":((count+2)//3)*(h+10)+10})
    thumbs = [creative.img(folder,f"screen-{j+1:02}.png",{}) for j in range(count)]
    sources = "".join(f'<img width="{w}" height="{h}" src="{pic}">' for pic in thumbs)
    page.set_content(f'<body style="margin:10px;display:grid;grid-template-columns:repeat(3,{w}px);gap:10px;background:#171819">{sources}')
    page.evaluate("()=>Promise.all(Array.from(document.images,im=>im.decode()))")
    page.screenshot(path=str(folder/"gallery.jpg"),type="jpeg",quality=94)
    p=card['palette']
    swatches=''.join(f'<div style="height:65px;background:{c};width:25%"></div>' for c in p.values())
    label=html.escape(card["name"])
    ref=html.escape(card["reference"])
    page.set_viewport_size({"width":1080,"height":660})
    page.set_content(f'''<style>{artboard.fonts()}body{{margin:0;background:#f6f5f1;color:#14151a;font:22px StudioUI}}
    main{{margin:36px;display:grid;grid-template-columns:1fr 1fr;gap:36px}}
    h1{{font:bold 70px/.98 StudioUI;letter-spacing:-.06em;margin:30px 0 20px;overflow-wrap:anywhere}}
    p{{line-height:1.4}}img{{max-height:580px;max-width:250px;object-fit:contain}}</style>
    <main><article><small>ASO STUDIO &nbsp; / &nbsp; DIRECTION STUDY</small><h1>{label}</h1>
    <p>{ref}</p><div style="display:flex;border:1px solid #ccc">{swatches}</div>
    <p>{html.escape(card["type"])} · {html.escape(card["motif"])}</p></article>
    <div style="display:flex;gap:12px"><img src="{thumbs[0]}"><img src="{thumbs[1]}"></div></main>''')
    page.evaluate("async()=>{await document.fonts.ready;await Promise.all(Array.from(document.images,im=>im.decode()))}")
    page.screenshot(path=str(folder/"mood.jpg"),type="jpeg",quality=92)


def resolve_shot(shot, slug):
    overrides = shot.get('treatments',{}).get(slug,{})
    check(set(overrides)<={"layout","headline","crop","focus","circle","background","label","alt","verified","evidence"},
          "Unknown panel treatment")
    if any(key in overrides and overrides[key] != shot.get(key) for key in ("headline","label","alt")):
        # A rewritten claim needs its own proof on a production plan.
        return {**shot, "verified":False, "evidence":"", **overrides}
    return {**shot, **overrides}


def render_direction(page, plan, card, root, out, media, dims, hashes):
    slug=card["id"]
    folder=out/slug
    folder.mkdir()
    style=plan.get("styles",{}).get(slug,{})
    art=creative.img(root,style["artwork"],hashes) if style.get("artwork") else None
    shots = [resolve_shot(s,slug) for s in plan['shots']]
    def draw(i, shot, fixes):
        uri, bounds=media[shot['file']]
        return measured(page,plan,card,i,shot,uri,bounds,dims,art,fixes,hashes[shot['file']])
    frames=[]
    for i,shot in enumerate(shots):
        frame=draw(i,shot,set())
        frame["sha256"]=output_png(page,folder/f'screen-{i+1:02}.png',dims,plan["platform"])
        frames.append(frame)
    report=critique.evaluate(frames)
    history=[]
    # Keep only improvements. Never rewrite claims, clear flags or raise a score by
    # relaxing a threshold. Every attempted adjustment stays in the audit trail.
    for iteration in range(2):
        if report['visual_ok'] or not report['retry']:
            break
        changed=False
        for i,shot in enumerate(shots):
            edits = {h["action"] for h in report["retry"] if h["frame"]==i+1}
            if not edits or edits.issubset(frames[i]["repairs"]):
                continue
            candidate=draw(i,shot,edits.union(frames[i]["repairs"]))
            updated=critique.evaluate([*frames[:i],candidate,*frames[i+1:]])
            rank=lambda r:(-len(r["must_fix"]),r["score"],-len(r["issues"]))
            better=rank(updated)>rank(report)
            history.append(dict(panel=i+1,edits=sorted(edits),before=report['score'],after=updated['score'],accepted=better))
            if better:
                candidate["sha256"]=output_png(page,folder/f'screen-{i+1:02}.png',dims,plan["platform"])
                frames[i]=candidate
                report=updated
                changed=True
        if not changed:
            break
    lead=dict(shots[0])
    if "variant" in plan:
        v=plan["variant"]
        check(set(v)<={"headline","evidence","verified"} and v["headline"].strip()!=lead['headline'].strip(),
              "Lead test must change only the headline")
        lead.update({"verified":False,"evidence":"",**v})
        change="headline"
    else:
        # One visible surface change, including for monochrome and single-line designs.
        original=lead.get("background",card["palette"]["bg"])
        lead["background"]=next(c for c in card["palette"].values() if c!=original)
        change="accent"
    variant=draw(0,lead,set(frames[0]["repairs"])-{"match_brand"})
    variant.update(change=change,sha256=output_png(page,folder/'variant.png',dims,plan['platform']))
    check(variant["sha256"]!=frames[0]["sha256"],"Identical A/B exports. Supply a different lead headline.")
    alternative=critique.evaluate([variant,*frames[1:]])
    report.update(frames=frames,variant=variant,variant_review=alternative,history=history,
                  placements=placement(page,plan,card,root,folder,hashes,art))
    contact(page,folder,card,dims,len(shots))
    return report


def campaign(page, source, out):
    root=source.parent.resolve()
    plan=read(source)
    dims=validate(plan)
    check(not out.is_symlink() and not out.exists(),"Choose a new campaign folder")
    media, hashes, counter = {}, {}, Counter()
    for shot in plan['shots']:
        file=shot["file"]
        if file in media:
            continue
        uri=creative.img(root,file,hashes)
        bounds,pixels=page.evaluate(SAMPLE,uri)
        check((bounds[0]>bounds[1])==(dims[0]>dims[1]),"Wrong orientation for "+file)
        media[file]=uri,bounds
        counter.update(dict(pixels))
    samples=[c for c,_ in counter.most_common(18)]
    cards=cards_for(plan,samples)
    out.mkdir(mode=0o700,parents=True)
    save(out/'directions.json',cards)
    save(out/'plan.json',plan)
    reports={}
    warnings=[]
    for card in cards:
        key=card["id"]
        report=render_direction(page,plan,card,root,out,media,dims,hashes)
        reports[key]=report
        warnings.extend(key+" • "+s for s in report['issues'])
        warnings.extend(key+" B • "+s for s in report['variant_review']['issues'])
    for file,(_,bounds) in media.items():
        if bounds[0]<.85*dims[0] or abs(bounds[0]/bounds[1]-dims[0]/dims[1])>.09:
            warnings.append(file+" • Review source resolution and aspect ratio.")
    ready=all(r["passed"] and r['variant_review']['passed'] for r in reports.values())
    status="DEMO ONLY" if plan["source_kind"]=="demo" else ("DRAFT FOR REVIEW" if ready else "HOLD FOR CORRECTION")
    proof.write(out,plan,cards,reports)
    qa=dict(status=status,build=plan["build"],locale=plan["locale"],platform=plan["platform"],device=plan["device"],
            source_kind=plan["source_kind"],dimensions=dims,samples=samples,inputs=hashes,reports=reports,
            checks_passed=ready,warnings=warnings,human_review_required=True,
            files={f.relative_to(out).as_posix():hashlib.sha256(f.read_bytes()).hexdigest()
                   for f in sorted(out.rglob("*")) if f.is_file()})
    save(out/"qa.json",qa)
    return dict(status=status,review=str(out/"review.html"),checks_passed=ready,
                scores={k:r["score"] for k,r in reports.items()},flags=len(warnings))


def local_plans(source):
    root=source.resolve().parent
    names=read(source)["plans"]
    check(isinstance(names,list) and names, "Use an array of plans")
    group={}
    for item in names:
        p=(root/item).resolve()
        check(not Path(item).is_absolute() and root in p.parents and p.is_file(),"Missing or external locale plan")
        spec=read(p)
        validate(spec)
        key=spec["locale"].lower()
        check(key not in group, "Duplicate locale")
        group[key]=p
    return group


def run(args):
    if args.brief:
        check(not args.locales and not args.out, "Use --brief with one plan and no output")
        return cards_for(read(args.plan))
    out=args.out
    check(out and not out.exists() and not out.is_symlink(), "Choose a new output directory")
    group=local_plans(args.plan) if args.locales else None
    if not group:
        validate(read(args.plan))
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        exe=os.getenv('ASO_CHROMIUM') or (None if Path(pw.chromium.executable_path).is_file()
                                          else shutil.which('chromium') or shutil.which('google-chrome'))
        browser=pw.chromium.launch(executable_path=exe)
        try:
            page=browser.new_page(offline=True,device_scale_factor=1)
            page.route("**/*",lambda r:r.abort())
            if group:
                out.mkdir(mode=0o700,parents=True)
                results={k:campaign(page,path,out/k) for k,path in group.items()}
                save(out/'locales.json',results)
                return results
            return campaign(page,args.plan,out)
        finally:
            browser.close()


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan",type=Path)
    parser.add_argument("out",type=Path,nargs="?")
    parser.add_argument("--strict",action="store_true",help="Exit 3 when a generated set has unresolved checks")
    parser.add_argument("--brief",action="store_true",help="Recommend three concepts without rendering")
    parser.add_argument("--locales",action="store_true",help="Read a manifest of localized media plans")
    try:
        opts=parser.parse_args()
        result=run(opts)
        print(json.dumps(result,ensure_ascii=False))
        if opts.strict and not opts.brief:
            jobs=list(result.values()) if opts.locales else [result]
            if any(not job["checks_passed"] for job in jobs):
                sys.exit(3)
    except ImportError as exc:
        sys.exit("Campaign rendering requires Playwright and Chromium. "+str(exc))
    except Exception as exc:
        sys.exit("Campaign incomplete. "+str(exc)[:400])

#!/usr/bin/env python3
"""Trusted local ASO command runner and JSON-lines API. No listener or store writes."""
import argparse, hashlib, html, importlib.util, json, os, platform, re, shutil, subprocess, sys
from pathlib import Path
from listing import unique_fields

BASE=Path(__file__).resolve().parent
TOOLS=("scan","research","listing","creative","campaign","capture","video","loop","measure")
def doctor():
    deps={k:shutil.which(k) is not None for k in ("ffmpeg","ffprobe","adb","xcrun")}
    deps["playwright"]=importlib.util.find_spec("playwright") is not None
    deps["configured_chromium"]=bool(os.environ.get("ASO_CHROMIUM"))
    if deps["ffmpeg"]:
        for option,names in [("-encoders",["libx264","aac"]),("-filters",["drawtext","bbox","freezedetect"])]:
            table=subprocess.run(["ffmpeg","-hide_banner",option],capture_output=True,text=True).stdout
            for x in names: deps[x]=bool(re.search(r"\s"+x+r"\s",table))
    return {"python":platform.python_version(),"host":platform.system(),"tools":deps,
            "note":"Presence only. Confirm device, browser launch and local rights before media capture."}

def invoke(op,argv):
    if op not in TOOLS+("doctor","build","init") or not isinstance(argv,list) or not all(isinstance(a,str) for a in argv):
        raise ValueError("Use a documented operation and a string argument list")
    cmd=[sys.executable,"-B",str(BASE/(op+".py"))] if op in TOOLS else [sys.executable,"-B",str(BASE/"studio.py"),op]
    run=subprocess.run(cmd+argv,capture_output=True,text=True,stdin=subprocess.DEVNULL)
    try: data=json.loads(run.stdout)
    except ValueError: data=run.stdout.strip()
    return dict(ok=run.returncode==0,code=run.returncode,result=data,diagnostic=run.stderr.strip()[:1800])

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"),object_pairs_hook=unique_fields)
def require(test,msg):
    if not test: raise ValueError(msg)
def path_under(root,name):
    require(isinstance(name,str) and not Path(name).is_absolute(),"Use relative input paths")
    path=(root/name).resolve()
    require(root in path.parents and path.is_file(),"Missing or external plan: "+name)
    return path
def fingerprint(p):
    with p.open("rb") as f:
        h=hashlib.sha256()
        for b in iter(lambda:f.read(1<<20),b''): h.update(b)
    return h.hexdigest()

def placement(out,plan,jobs):
    esc=html.escape
    parts=['''<!doctype html><html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Listing review</title><style>
    body{background:#eeeff3;color:#18191b;font:16px -apple-system,BlinkMacSystemFont,Arial,sans-serif;max-width:1080px;margin:4% auto;padding:0 20px}
    h1{letter-spacing:-.05em}main{display:flex;gap:20px;flex-wrap:wrap;align-items:start}
    section{width:min(390px,100%);border-radius:25px;overflow:hidden;background:white;padding-bottom:12px}
    small{display:block;min-height:29px;letter-spacing:.08em;color:#656674;padding:17px;font-size:11px;text-transform:uppercase}
    img,video{display:block;width:100%;border-radius:12px}video{max-height:560px;background:#111}
    article{margin:14px 17px}b,span{display:block;text-overflow:ellipsis;overflow:hidden;white-space:nowrap;width:100%}b{font-size:19px}span{color:#676776;margin-top:4px;font-size:14px}
    .row{display:flex;gap:7px;overflow-x:auto;margin:0 15px 5px}.row img{width:calc((100% - 14px) / 3);height:auto;flex-shrink:0}
    .lead{margin:0 15px 15px;width:calc(100% - 30px)}details{padding:16px}pre{white-space:pre-wrap;font:inherit}
    @media(max-width:420px){body{padding:0 9px}b{font-size:17px}article{margin:11px 12px}}
    </style><h1>Listing review</h1><p>Local simulations for copy and crop review. Store layouts, placement and truncation vary. No rankings or ratings are simulated.</p><main>''']
    for job in jobs:
        store=job["store"]
        meta=plan[store]
        label=esc(store+' / '+job['device']+' / '+job['kind']+' / '+plan['locale'])
        name=esc(meta.get("name" if store=="apple" else "title") or "Missing title")
        subtitle=esc(meta.get("subtitle" if store=="apple" else "short_description") or "")
        text=f'<article dir="auto"><b>{name}</b><span>{subtitle}</span></article>'
        folder=job["folder"]
        if job["op"]=="campaign":
            parts.append(f'<section><small>{label} • Campaign</small>{text}<article><a href="{folder}/review.html">Compare three art directions</a></article></section>')
            continue
        if job["op"]=="video":
            movie=next((out/folder).glob("*preview.mp4"))
            parts.append(f'<section><small>{label} • Preview</small>{text}<video controls muted playsinline poster="{folder}/poster.png" src="{movie.relative_to(out).as_posix()}"></video></section>')
            continue
        root=out/folder/("demo-only" if job["kind"]=="demo" else "draft")
        def image(p,css=""):
            return f'<img class="{css}" src="{p.relative_to(out).as_posix()}" alt="{esc(p.stem)}">' if p.is_file() else ""
        pics=sorted(root.glob('screen-*.png'))
        row='<div class="row">'+''.join(image(f) for f in pics)+'</div>'
        header=image(root/"header.png") or image(root/"universal.png")
        search=image(root/"search.png","lead") or image(root/"universal.png","lead")
        if store=="play": header=image(root/"feature.png")
        if search: parts.append(f'<section><small>{label} • Dedicated search</small>{text}{search}</section>')
        if pics and store=="apple":
            parts.append(f'<section><small>{label} • Screenshot fallback</small>{text}{row}</section>')
        desc=esc(meta.get("description" if store=="apple" else "full_description") or "")
        if store=="apple":
            desc+="\\n\\nPrivate keyword field\\n"+esc(meta.get("keywords") or "Missing")+"\\n\\nPromotional text\\n"+esc(meta.get("promotional_text") or "None")
        else:
            desc+="\\n\\nConsole tags\\n"+esc(", ".join(meta.get("tags") or []) or "None")
        parts.append(f'<section><small>{label} • Product page</small>{header}{text}{row}<details><summary>Copy and discovery fields</summary><pre>{name}\n{subtitle}\n\n{desc}</pre></details></section>')
    if not jobs:parts.append('<p>Metadata only. See metadata/audit.json and the exported text fields.</p>')
    parts.append('</main></html>')
    (out/"review.html").write_text(''.join(parts),encoding="utf8")

def build(batch,out):
    batch=batch.resolve()
    plan=read(batch)
    require(isinstance(plan,dict) and set(plan)<={"listing","creative","video","loops","campaign"},"Unknown batch fields")
    root=batch.parent
    listing=path_under(root,plan["listing"])
    meta=read(listing)
    require(all(isinstance(meta[k],str) and meta[k].strip() for k in ("build","locale")),"Set a string locale and build")
    out=out.resolve() if not out.is_symlink() else out
    require(not out.exists() and not out.is_symlink(),"Choose a new output path")
    jobs=[]
    for op in ("creative","campaign","video"):
        group=plan.get(op,[])
        require(isinstance(group,list),op+" must be a list")
        for i,n in enumerate(group,1):
            path=path_under(root,n)
            cfg=read(path)
            store,device=cfg["platform"],cfg["device"]
            require(store in ("apple","play") and store in meta and re.fullmatch("[a-z-]+",device),"Check store/device match")
            require(cfg["locale"]==meta["locale"] and cfg["build"]==meta["build"],"Build and locale must match across plans")
            jobs.append(dict(store=store,device=device,op=op,kind=cfg["source_kind"],plan=n,folder=f'{op}-{i:02}-{store}-{device}'))
    out.mkdir(parents=True,mode=0o700)
    notes=[]
    def perform(op,*args):
        r=invoke(op,[str(a) for a in args])
        if not r['ok']: raise ValueError(op+' failed. Inspect incomplete directory. '+str(r['diagnostic'] or r["result"])[:800])
        return r["result"]
    report=perform('listing',listing,out/'metadata')
    notes+=report['warnings']+report['missing']
    for job in jobs:
        p=path_under(root,job["plan"])
        job["plan_sha256"]=fingerprint(p)
        perform(job["op"],p,out/job["folder"])
        qa=read(out/job["folder"]/"qa.json")
        notes+=[job["folder"]+": "+str(w) for w in qa.get('warnings',[])]
    for i,l in enumerate(plan.get("loops",[]),1):
        key=l["placement"]
        require(key in ("header","search") and isinstance(l["creative"],int) and 1<=l["creative"]<=len(plan.get('creative',[])),"Check loop placement and creative index")
        j=jobs[l["creative"]-1]
        src=out/j['folder']/("demo-only" if j["kind"]=="demo" else "draft")/(key+".png")
        result=perform("loop",key,src,out/f"loop-{i:02}-{key}","--seconds",l.get("seconds",6))
        notes+=result.get("warnings",[])
    placement(out,meta,jobs)
    result=dict(status="DEMO ONLY" if any(j["kind"]=="demo" for j in jobs) else "REVIEW REQUIRED",locale=meta["locale"],build=meta["build"],review=notes,jobs=jobs,
                listing_sha256=fingerprint(listing),batch_sha256=fingerprint(batch),
                files={str(f.relative_to(out)):fingerprint(f) for f in sorted(out.rglob("*")) if f.is_file()})
    (out/"manifest.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    return dict(status=result['status'],files=len(result['files']),flags=len(notes),manifest=str(out/'manifest.json'))

def main():
    if len(sys.argv)>1 and sys.argv[1] in TOOLS:
        return subprocess.call([sys.executable,'-B',str(BASE/(sys.argv[1]+".py")),*sys.argv[2:]])
    ap=argparse.ArgumentParser(description=__doc__,epilog="Direct commands: "+", ".join(TOOLS)+". Use <command> --help.")
    sp=ap.add_subparsers(dest="action",required=True)
    for action in ("doctor","api"):sp.add_parser(action)
    sp.add_parser("init").add_argument("dest",type=Path)
    build_cmd=sp.add_parser("build")
    build_cmd.add_argument("batch",type=Path)
    build_cmd.add_argument("dest",type=Path)
    args=ap.parse_args()
    if args.action=="api":
        for raw in sys.stdin:
            req_id=None
            try:
                req=json.loads(raw,object_pairs_hook=unique_fields)
                require(isinstance(req,dict) and isinstance(req.get("op"),str),"Pass an operation")
                req_id=req.get("id")
                response=invoke(req["op"],req.get("args",[]))
            except (OSError,ValueError,TypeError,KeyError,RecursionError) as e:
                response=dict(ok=False,code=2,diagnostic=str(e)[:500])
            print(json.dumps(dict(id=req_id,**response)),flush=True)
        return 0
    if args.action=="init":
        shutil.copytree(BASE.parent/"assets",args.dest,ignore=shutil.ignore_patterns("faces.json"))
        result={"plans":str(args.dest),"note":"Replace sample values, remove unused plans and use only cleared local inputs."}
    elif args.action=="doctor":result=doctor()
    else:result=build(args.batch,args.dest)
    print(json.dumps(result,ensure_ascii=False))
    return 0

if __name__=="__main__":
    try: sys.exit(main())
    except (OSError,ValueError,KeyError,TypeError,IndexError,AttributeError) as e:
        sys.exit("studio: "+str(e)[:900])

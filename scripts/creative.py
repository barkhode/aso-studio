#!/usr/bin/env python3
"""Render local UI captures as native-size store images. No network or generative UI."""
import os, argparse, base64, hashlib, html, json, re, shutil, struct, sys
from pathlib import Path

SCREENS = {"iphone":(1320,2868),"ipad":(2064,2752),"duo-inner":(2007,2853),
           "duo-outer":(1398,2034),"phone":(1080,1920),"tablet":(1440,2560)}
ART = {"header":(3840,1646,1097,493,1646,661),"search":(3840,2560,836,765,2168,1030),
       "universal":(5244,2950,1921,660,1402,962),"feature":(1024,500,192,112,640,276)}
# Values are background, ink, accent and ribbon. The last is intentionally decorative.
PALETTES = {
 "track":[("#15161b","#ffffff","#d8ff4f","#34363e"),("#d8ff4f","#111217","#384200","#bbeb2a"),("#a999ff","#131225","#2e185d","#9984fa"),("#f4f3eb","#111217","#5134d0","#ddd9cf"),("#ff9060","#231608","#4f1b04","#ff7841"),("#1e2130","#ffffff","#ac9fff","#3e4158")],
 "tide":[("#0c398b","#ffffff","#9bffec","#1449ad"),("#e4fff8","#06193d","#074a86","#9ceddf"),("#111d36","#ffffff","#9bffec","#193464")],
 "paper":[("#f8f6ef","#151412","#763900","#eae5d8"),("#211a19","#fff9ea","#ffbf8d","#412d2a")],
 "pop":[("#312391","#ffffff","#ffd6fc","#4934c7"),("#ffdae9","#2d1536","#7a1559","#ffbcd5"),("#38194e","#ffffff","#ffe4a5","#572371")]
}
def check(ok,why):
    if not ok: raise ValueError(why)

def color(c):
    check(isinstance(c,str) and re.fullmatch(r"#[0-9a-fA-F]{6}",c),"Colors must be #RRGGBB")
    return c

def contrast(a,b):
    def y(c):
        t = [int(c[i:i+2],16)/255 for i in (1,3,5)]
        return .05+sum(k*(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for k,v in zip((.2126,.7152,.0722),t))
    return max(y(a),y(b))/min(y(a),y(b))

def img(root,name,hashes):
    p=(root/name).resolve()
    check(root.resolve() in p.parents and p.is_file() and p.stat().st_size<=40000000,"Missing, outside plan or too large: "+str(name))
    b=p.read_bytes()
    fmt="png" if b.startswith(b"\x89PNG\r\n\x1a\n") else "jpeg" if b[:3]==b"\xff\xd8\xff" else None
    check(fmt,"Use a real PNG or JPEG for "+name)
    hashes[name]=hashlib.sha256(b).hexdigest()
    return "data:image/"+fmt+";base64,"+base64.b64encode(b).decode()

def wrap(body,lang,font,demo=False):
    tag='<small>DEMO</small>' if demo else ''
    return f'''<!doctype html><html lang="{lang}" dir="auto"><meta charset="utf-8"><style>
    *{{margin:0;padding:0;box-sizing:border-box}}body{{overflow:hidden;font-family:"{font}",Inter,Arial,sans-serif}}
    div,svg,img,small,h1{{position:absolute;display:block}} small{{z-index:5;bottom:1.4vmin;right:1.4vmin;padding:.45vmin .9vmin;color:white;background:#171717db;font:bold 1.65vmin Arial;letter-spacing:.07em;border-radius:.45vmin}}
    h1{{font-weight:850;letter-spacing:-.055em;line-height:1.01;white-space:pre;font-kerning:normal;text-wrap:nowrap}}
    </style><body>{body}{tag}</body></html>'''

def ribbon(i,H,col):
    # The two Bezier segments share endpoint tangents at each store boundary.
    y=H*.51
    d=1 if i%2==0 else -1
    return f'''<svg style="width:100%;height:100%" viewBox="0 0 1000 {H}" preserveAspectRatio="none">
    <path fill="none" d="M-1 {y} c236 {d*-400} 765 {d*-400} 1002 0" stroke="{col}" stroke-width="270"/>
    <path fill="none" d="M-1 {y} c236 {d*-400} 765 {d*-400} 1002 0" stroke="#ffffff" opacity=".43" stroke-width="4" stroke-dasharray="11 15"/></svg>'''

def lines(value,n):
    check(isinstance(value,str) and value.strip() and len(value)<=100 and len(value.split('\n'))<=n and all(t.strip() for t in value.split('\n')),"Use 1–%d short, nonempty headline lines"%n)
    return html.escape(value,quote=True)

def screenshot(plan,shot,i,w,h,root,palette,hashes):
    play=plan["platform"]=="play"
    wide=w>h
    tablet=w/h>.63
    bg,ink,accent,wave=[color(x) for x in shot.get("colors",palette[i%len(palette)])]
    title=lines(shot["headline"],2 if play or tablet else 3)
    emphasis=shot.get("emphasis")
    if emphasis:
        word=html.escape(emphasis)
        check(emphasis in shot["headline"],"emphasis must occur in headline")
        title=title.replace(word,f'<span style="color:{accent}">{word}</span>',1)
    check(min(contrast(bg,ink),contrast(bg,accent) if emphasis else 22)>=3,"Headline contrast below 3:1")
    layout=shot.get("layout","top")
    check(layout in ("top","bottom","tilt","full"),"Unknown layout")
    check(not play or layout!="tilt","Avoid perspective or tilt on Play")
    src=img(root,shot["file"],hashes)
    if layout=="full":
        return f'<img class="capture" src="{src}" style="width:100%;height:100%;object-fit:contain;background:{bg}">',0
    cut=layout=="bottom"
    H=h*1000/w
    ycut=.19 if play else .245 if not tablet else .20
    space=h*ycut
    css="bottom" if cut else "top"
    snip=f'<div style="width:100%;height:100%;background:{bg}"></div>'
    if shot.get("backdrop"):
        backdrop=img(root,shot["backdrop"],hashes)
        direction="to top" if cut else "to bottom"
        snip+=f'<img src="{backdrop}" style="width:100%;height:100%;object-fit:cover"><div style="width:100%;height:100%;background:linear-gradient({direction},{bg}f5,{bg}cc 18%,{bg}08 43%)"></div>'
    if plan.get("ribbon",False): snip+=ribbon(i,H,wave)
    side=shot.get("align","center")
    check(side in ("start","center"),"Use start or center alignment")
    width=w*(.88 if not wide else .90)
    fontsize=int(min(w*(.133 if not tablet else .097),space*.80/title.count('\n') if title.count('\n') else space*.83))
    snip+=f'<h1 dir="auto" style="{css}:{space*.035}px;left:{(w-width)/2}px;font-size:{fontsize}px;color:{ink};width:{width}px;text-align:{side}">{title}</h1>'
    angle=0 if tablet or layout!="tilt" else (-5 if i%2==0 else 5)
    size=.904 if not wide else .74
    if tablet and not wide: size=.85
    if angle: size=.86
    if play:
        style=f'width:{100*size}%;left:{(1-size)*50}%;{css}:{space}px;'
    else:
        style=f'width:{100*size}%;left:{(1-size)*50}%;{css}:{space}px;border:.82vw solid #15151a;border-radius:{3.5 if tablet else 7}vw;box-shadow:0 0 0 .18vw #ffffffa3,0 3vw 7vw #0003;transform:rotate({angle}deg);'
    fit=shot.get("fit",cut or wide)
    check(isinstance(fit,bool),"fit must be true or false")
    snip+=f'<img class="capture" data-fit="{int(fit)}" style="{style}" src="{src}">'
    if shot.get("sticker"):
        check(not play,"Avoid decorative sticker overlays on Play")
        uri=img(root,shot["sticker"],hashes)
        snip+=f'<img style="width:23vw;height:24vw;object-fit:contain;{css}:{space*.79}px;right:-1.5vw;transform:rotate(9deg)" src="{uri}">'
    return snip,space

def banner(root,key,spec,colors,hashes):
    w,h,x,y,sw,sh=ART[key]
    bg,ink,accent,wave=[color(c) for c in spec.get("colors",colors)]
    b=f'<div style="width:100%;height:100%;background:radial-gradient(ellipse at 50% 95%,{wave},{bg} 79%)"></div>'
    if spec.get("flat"):
        b=f'<div style="width:100%;height:100%;background:{bg}"></div>'
    elif spec.get("backdrop"):
        b+=f'<img style="width:100%;height:100%;object-fit:cover" src="{img(root,spec["backdrop"],hashes)}">'
    else:
        # Elliptical tracks flank the safe zone. Their edges are intentionally expendable.
        for j in range(15):
            rx=sw*(.66+j*.066)
            ry=sh*(.84+j*.109)
            b+=f'<div style="width:{2*rx}px;height:{2*ry}px;left:{w/2-rx}px;top:{y+sh/2-ry}px;border-radius:50%;transform:rotate(-18deg);border:{w*(.016 if j in (4,10) else .0013)}px solid {accent};opacity:{.65 if j==4 else .21}"></div>'
    pair=spec.get("pair")
    for j,subject in enumerate([spec,pair] if pair else [spec]):
        src=img(root,subject["file"],hashes)
        # Optional second item fits beside the first within the same art safe area.
        frac=.387 if key=="feature" else .485
        cw=sw*frac if pair else sw
        cx=x+j*sw*(1-frac)
        crop=subject.get("crop")
        style=f'left:{cx}px;top:{y}px;width:{cw}px;height:{sh}px;'
        if crop:
            check(len(crop)==4 and all(type(v)==int and v>=0 for v in crop) and min(crop[2:])>0,"crop requires pixel x,y,width,height")
            a,t,u,v=crop
            f=min(cw/u,sh/v)*.965
            r='50%' if subject.get("circle") else f'{min(u,v)*f*.07}px'
            b+=f'<div style="left:{cx+(cw-u*f)/2}px;top:{y+(sh-v*f)/2}px;width:{u*f}px;height:{v*f}px;overflow:hidden;border-radius:{r};box-shadow:0 1.5vw 3vw #0004"><img class="capture" data-crop="{a+u},{t+v}" src="{src}" style="left:{-a*f}px;top:{-t*f}px;transform:scale({f});transform-origin:top left"></div>'
        else: b+=f'<img class="capture" src="{src}" style="{style}object-fit:contain">'
    return b

def render(pw,plan,root,out):
    executable=os.environ.get("ASO_CHROMIUM") or (None if Path(pw.chromium.executable_path).exists() else shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome"))
    browser=pw.chromium.launch(executable_path=executable,headless=True)
    page=browser.new_page(device_scale_factor=1,offline=True)
    page.set_default_timeout(20000)
    page.route("**/*",lambda r:r.abort())
    hashes,items,warnings={},{},[]
    platform,device,kind=plan["platform"],plan["device"],plan["source_kind"]
    apple=platform=="apple"
    check(apple or platform=="play","Choose apple or play")
    check(device in (("iphone","ipad","duo-inner","duo-outer") if apple else ("phone","tablet")),"Wrong device family")
    check(kind in ("device","demo") and str(plan["build"]).strip(),"Specify device or demo and identify build")
    lang=plan["locale"]
    check(re.fullmatch("[a-zA-Z0-9-]{2,35}",lang),"Invalid locale")
    font=plan.get("font","Inter")
    check(re.fullmatch(r"[\w -]{1,55}",font),"Use a local font family name")
    palette=PALETTES[plan.get("palette","track")]
    shots=plan.get("shots",[])
    banners=plan.get("art",{})
    check(shots or banners,"Specify shots or art")
    if shots:
        check((1<=len(shots)<=10 if apple else 2<=len(shots)<=8),"Screenshot count outside phone limits")
        if not apple and len(shots)<4: warnings.append("Consider four or more Play app images for recommendation formats.")
    orient=plan.get("orientation","portrait")
    check(orient in ("portrait","landscape"),"Invalid orientation")
    dims=SCREENS[device][::1 if orient=="portrait" else -1]
    assets=out/("demo-only" if kind=="demo" else "draft")
    assets.mkdir(parents=True)
    review=out/"review"
    review.mkdir()
    sources=set()
    def export(name,body,w,h,space=0,alt=""):
        page.set_viewport_size({"width":w,"height":h})
        page.set_content(wrap(body,lang,font,kind=="demo"))
        stats=page.evaluate("""async s=>{
          await Promise.all(Array.from(document.images).map(im=>im.decode())); await document.fonts.ready;
          const el=document.querySelector('.capture'),h=document.querySelector('h1');
          for(let el of document.querySelectorAll('.capture')){ const [a,b]=(el.dataset.crop||'0,0').split(',').map(Number);
          if(el.naturalWidth<a||el.naturalHeight<b) throw Error("Crop outside source"); }
          if (el.dataset.fit==='1'){
            let w=Math.min(el.offsetWidth,(innerHeight-s-.046*innerHeight)*el.naturalWidth/el.naturalHeight);
            el.style.width=w+'px';el.style.left=(innerWidth-w)/2+'px'
          }
          if(h){
            let n=parseFloat(h.style.fontSize);
            while(n>12 && (h.scrollWidth>h.clientWidth+1||h.offsetHeight>s*.84)) h.style.fontSize=(--n)+'px';
            h.style[h.style.top?'top':'bottom']=(s-h.offsetHeight)*.52+'px';
          }
          const box=(el.dataset.crop ? el.parentElement : el).getBoundingClientRect();
          return {off_edge:box.bottom>innerHeight+1||box.y< -1||box.x< -1||box.right>innerWidth+1,input:[el.naturalWidth,el.naturalHeight],font_px:h?parseInt(h.style.fontSize):null,headline_fraction:h?h.offsetHeight/innerHeight:0};
        }""",space)
        if stats["font_px"]:
            check(stats["font_px"]>=min(w,h)*.051,"Shorten headline for "+name)
        if name.startswith("screen"):
            iw,ih=stats["input"]
            if stats["off_edge"]: warnings.append(name+" is intentionally cropped. Confirm no key UI is cut or use fit.")
            check((iw>ih)==(w>h),"Capture orientation mismatch in "+name)
            if iw<.85*w: warnings.append(name+" source resolution may be insufficient.")
            if abs(iw/ih-w/h)>.09: warnings.append(name+" check source device ratio and crop.")
        p=assets/(name+".png")
        raw=page.screenshot(path=str(p),type="png",omit_background=False)
        check(struct.unpack(">II",raw[16:24])==(w,h) and raw[25]==2,"Expected opaque RGB PNG at target dimensions")
        check(apple or len(raw)<=8000000,"Play PNG exceeds conservative 8 MB cap. Reduce image noise.")
        items[p.name]=dict(width=w,height=h,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),alt=alt,**stats)
        if name in ART:
            x,y,sw,sh=ART[name][2:]
            items[p.name]["guide"]=[x,y,sw,sh]
            page.evaluate("""([x,y,w,h])=>{const d=document.createElement('div');d.style.cssText='position:absolute;box-shadow:0 0 0 9000px #1416238c;outline:5px dashed white;left:'+x+'px;top:'+y+'px;width:'+w+'px;height:'+h+'px';document.body.append(d)}""",[x,y,sw,sh])
            page.screenshot(path=str(review/(name+"-guide.jpg")),type="jpeg",quality=80)
    for i,shot in enumerate(shots):
        if shot["file"] in sources: warnings.append("Duplicate source for panel "+str(i+1))
        sources.add(shot["file"])
        if shot.get("backdrop"): warnings.append("Check contrast over background art on panel "+str(i+1))
        if not shot.get("alt"): warnings.append("Missing alt text on panel "+str(i+1))
        if re.search(r'(?i)\b(best|free|unlimited|download|install now|guaranteed|star[s]?)\b|[$€£]|#1',shot["headline"]): warnings.append("Review possible promotion or claim on panel "+str(i+1))
        if not apple and len(shot.get("alt",""))>140: warnings.append("Shorten Play alt text to 140 characters or less on panel "+str(i+1))
        body,space=screenshot(plan,shot,i,*dims,root,palette,hashes)
        export(f"screen-{i+1:02}",body,*dims,space,shot.get("alt",""))
    for k,v in banners.items():
        check(k in (("header","search","universal") if apple else ("feature",)),"Unknown placement or wrong store")
        if not apple and not 0<len(v.get("alt",""))<=140: warnings.append("Supply Play graphic alt text within 140 characters.")
        export(k,banner(root,k,v,palette[2%len(palette)] if k=="feature" else palette[0],hashes),*ART[k][:2],alt=v.get("alt",""))
    if shots:
        w,h=dims
        n=min(3,len(shots))
        width=360 if w<h else 540
        height=round(h*width/w)
        thumbs="".join('<img style="width:100%;position:relative;border-radius:12px" src="'+img(assets,f"screen-{j+1:02}.png",{})+'">' for j in range(len(shots)))
        page.set_viewport_size({"width":n*(width+16)+16,"height":((len(shots)+n-1)//n)*(height+16)+16})
        page.set_content(f'<body style="margin:16px;background:#e8e9ed;display:grid;grid-template-columns:repeat({n},{width}px);gap:16px">{thumbs}</body>')
        page.screenshot(path=str(review/"gallery.jpg"),type="jpeg",quality=94)
    browser.close()
    qa=dict(platform=platform,locale=lang,device=device,build=plan["build"],source_kind=kind,status="DEMO ONLY" if kind=="demo" else "DRAFT FOR VISUAL REVIEW",files=items,inputs=hashes,warnings=warnings,
        review=["Check each headline at actual thumbnail size, including RTL and missing glyphs.","Verify visible proof, entitlement, consent, localization, crop and rights for each source.","Use the store preview to check all sizes, overlay positions and any center play button."])
    (out/"qa.json").write_text(json.dumps(qa,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    return qa

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("plan",type=Path)
    a.add_argument("out",type=Path)
    args=a.parse_args()
    try:
        from playwright.sync_api import sync_playwright,Error
    except ImportError:
        sys.exit("Install playwright for Python and its Chromium browser. See references/creative.md")
    try:
        check(not args.out.exists(),"Choose a new output directory")
        plan=json.loads(args.plan.read_text(encoding="utf8"))
        with sync_playwright() as pw:
            qa=render(pw,plan,args.plan.resolve().parent,args.out)
        print(json.dumps({"status":qa["status"],"files":list(qa["files"]),"warnings":qa["warnings"]}))
    except (KeyError,Error,ValueError,TypeError,OSError) as e:
        sys.exit("Render incomplete. Check inputs and use a fresh path. "+str(e)[:450])
if __name__=="__main__": main()

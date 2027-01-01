from playwright.sync_api import sync_playwright
from pathlib import Path
import json,subprocess,sys,os,shutil
timeline=[(0,"render('Home')"),(57,"document.querySelector('.row.card').click()"),(103,"$('#m0').click()"),(114,"$('#m0').click()"),(125,"$('#m0').click()"),(154,"$('.button').click()"),(207,"$('.button').click()"),(461,"$('#Stats').click()")]
screens=[
 ('work','Time every\nround','round','tilt',0,'The work timer counts down with the active round number.'),
 ('build','Set work\nand rest','and rest','top',0,'Edit work, rest and round counts using the interval editor.'),
 ('rest','See when\nto recover','recover','top',0,'The purple clock shows remaining rest and the next work interval.'),
 ('home','Pick a\npreset','preset','bottom',0,'Choose Quick HIIT or Tempo set in the preset list.'),
 ('skip','Pause or\nskip ahead','ahead','bottom',0,'Paused timer with resume and skip controls.'),
 ('stats','Track your\nweek','week','top',0,'Daily minutes and activity with seven bars and recent sessions.')]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('ASO_CHROMIUM') or (None if Path(pw.chromium.executable_path).exists() else shutil.which('chromium') or shutil.which('google-chrome')))
 for device,w,h in [('iphone',440,956),('phone',360,640)]:
    p=b.new_page(offline=True,viewport={"width":w,"height":h},device_scale_factor=3)
    p.goto(Path("timer.html").resolve().as_uri())
    p.evaluate("document.fonts.ready")
    def shot(name,js):
        p.evaluate(js);p.screenshot(path=device+"-"+name+".png")
    shot("home","render('Home')")
    shot("build","render('Build')")
    shot("work","phase=0;elapsed=10;active=true;last=performance.now();render('Timer')")
    shot("skip","elapsed=21;active=false;render('Timer')")
    shot("rest","phase=1;elapsed=6;active=true;last=performance.now();render('Timer')")
    plan=dict(source_kind='demo',build='Repdeck browser 1.0',locale='en-US',device=device,platform='apple' if device=='iphone' else 'play',shots=[dict(file=device+'-'+n+'.png',headline=t,emphasis=e,layout=layout if device=='iphone' or layout!='tilt' else 'top',fit=n in ('home','skip','stats'),alt=alt) for n,t,e,layout,u,alt in screens])
    shot("stats","render('Stats')")
    plan['art']={'header':{'file':'mark.png'},'search':{'file':'iphone-work.png','circle':True,'crop':[80,629,1160,1160],'pair':{'file':'iphone-rest.png','circle':True,'crop':[80,629,1160,1160]}},'universal':{'file':'mark.png'}} if device=='iphone' else {'feature': {'file': 'phone-work.png', 'circle': True, 'crop': [127, 370, 826, 826], 'pair': {'file': 'phone-rest.png', 'crop': [127, 370, 826, 826], 'circle': True}, 'alt': 'A lime work clock and a purple rest clock show the change between intervals.'}}
    Path(device+'.json').write_text(json.dumps(plan,indent=2))
# Save the editable art brief next to the exact demo captures.
    from base64 import b64decode
    Path("track.jpg").write_bytes(b64decode(Path('track.b64').read_bytes()))
    titles = ["Interval\ntimer.", "40s on.\n20s off.", "Catch your\nbreath.",
              "Pick your\npreset.", "Pause. Skip.\nResume.", "Your week\nin minutes."]
    quiet = ["Time your\nintervals.", "Choose your\nwork & rest.", "See when to\ngo again.",
             "Start with\na preset.", "Take a\nbreather.", "Your week,\nday by day."]
    track = ["Run your\nintervals.", "40 on.\n20 off.", "Rest for\n20 seconds.",
             "Choose your\nworkout.", "Skip an\ninterval.", "Track your\nminutes."]
    labels = ["Tempo set","Custom timer","Recovery","Presets","Mid-round","Activity"]
    race_bg = ["#111216","#daff4c","#ad9cfe","#111216","#f9f8f3","#daff4c"]
    paper_bg = ["#f5f2e9","#22231d","#e1dbfa","#e5f4b7","#22231d","#f5f2e9"]
    cuts = [(197,609),(200,681),(115,688),(193,772),(472,810),(189,588)]
    details = [(197,609),(200,681),(198,689),(192,772),(310,795),(119,590)]
    source = json.loads(Path(device+".json").read_text())
    source.update(brand=dict(name="Repdeck", category="Sports and fitness", audience="Runners",
                            voice="Precise training partner", colors=["#daff4c","#ad9cfe","#111216","#f9f8f3","#f5f2e9","#22231d","#e1dbfa","#e5f4b7"]),
                  title="Repdeck: Interval Timer", subtitle="Set work, rest and rounds",
                  directions=["swiss","editorial","panorama"],
                  styles=dict(swiss=dict(name="Race day"),editorial=dict(name="Studio"),
                              panorama=dict(name="Trackside",artwork="track.jpg",rights="Original generated track artwork for this demo.",palette=dict(bg="#281410",ink="#fff7ea",accent="#ffba90",secondary="#f47b4a"))),
                  variant=dict(headline="Time every\nround.",verified=True,evidence="Timer screen shows a running work interval in round one."))
    source.pop("font",None)
    for i, shot in enumerate(source["shots"]):
        for key in ("layout","fit","emphasis"):
            shot.pop(key,None)
        shot.update(headline=titles[i],label=labels[i],surface="#111216",
                    verified=True,evidence="Repdeck browser demo. "+shot["alt"])
        a,end=cuts[i]
        c,d=details[i]
        by_style=dict(swiss=dict(background=race_bg[i]),
                      editorial=dict(headline=quiet[i],background=paper_bg[i]),
                      panorama=dict(headline=track[i]))
        if device=="iphone":
            shot["crop"]=[0,a*3,1320,(end-a)*3]
            by_style["editorial"]["crop"]=[0,3*c,1320,3*(d-c)]
            if i==0:
                by_style["swiss"]["crop"]=[42,590,1236,1236]
                for key in ("editorial","panorama"):
                    by_style[key].update(crop=[42,590,1236,1236],circle=True)
                shot["focus"]=[300,974,720,500]
            if i==4:
                by_style["swiss"]["headline"]="Pause.\nSkip.\nResume."
                by_style["panorama"]["headline"]="Skip an\ninterval."
        else:
            by_style["panorama"]["headline"]=titles[i]
        for treatment in by_style.values():
            treatment.update(verified=True,evidence=shot["evidence"])
        shot["treatments"]=by_style
    Path(device+"-campaign.json").write_text(json.dumps(source,indent=2)+'\n')
    p.close()
 p=b.new_page(offline=True,viewport={"width":2000,"height":620})
 p.goto(Path("mark.html").resolve().as_uri())
 p.evaluate("document.fonts.ready")
 p.screenshot(path="mark.png",omit_background=True)
 p.close()
 if 'video' in sys.argv:
    p=b.new_page(offline=True,viewport={"width":443,"height":960},device_scale_factor=2)
    p.goto(Path("timer.html").resolve().as_uri())
    p.evaluate("document.fonts.ready")
    p.evaluate("tween=false;window.ms=0;performance.now=()=>window.ms")
    ff=subprocess.Popen('ffmpeg -hide_banner -loglevel error -y -f image2pipe -vcodec mjpeg -r 30 -i - -an -c:v libx264 -threads 4 -crf 12 -pix_fmt yuv420p take.mp4'.split(),stdin=subprocess.PIPE)
    for frame in range(552):
        if frame==1: p.evaluate('tween=true')
        p.evaluate('ms='+str(1000*frame/30)+';'+dict(timeline).get(frame,'')+';paint()')
        p.evaluate("""f=>{for(let a of document.getAnimations()){a.pause();a.currentTime=Math.min(200,f*1000/30)}}""",frame-max(at for at,_ in timeline if at<=frame))
        ff.stdin.write(p.screenshot(type='jpeg',quality=98))
    ff.stdin.close();assert ff.wait()==0
 b.close()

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

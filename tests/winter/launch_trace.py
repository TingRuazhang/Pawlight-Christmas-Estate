from pathlib import Path
from playwright.sync_api import sync_playwright
import sys
base=Path(__file__).resolve().parents[2]
with sync_playwright() as pw:
    for mode in (sys.argv[1:] or ['base','reduce','lazy','silent']):
        b=pw.chromium.launch(channel='chrome',headless=True,args=['--disable-background-timer-throttling','--disable-renderer-backgrounding'])
        p=b.new_page(viewport=dict(width=1920,height=1080))
        p.on('pageerror',lambda e: print('ERROR',e))
        if mode.startswith('lag') or mode in ('noaudio','noStart','nolayers','noglow','nofont','noveil','nocontrol','stay','simple','unblock','postpone','normgl'):
            code=(base/'web/index.html').read_text(encoding='utf-8-sig')
            code=code.replace('  <head>','  <head>')
            if mode=='noaudio':code=code.replace('tryStartMusic(false);','void 0;')
            if mode=='noStart':code=code.replace('tryStartMusic(false);','void 0;').replace('ensureAudioCtx();','null;')
            if mode=='simple':code=code.replace('$("#enter").onclick = startCinematicSequence;', """$("#enter").onclick = ()=>{cinematicVideo.style.opacity=1;cinematicVideo.play()}""")
            if mode=='nolayers':code=code.replace('startSnow();','').replace('showCoverScene();','')
            if mode=='noglow':code=code.replace('</head>','<style>#coverGlow,#snow{display:none!important}</style></head>')
            if mode=='noveil':code=code.replace('veilEl.classList.add("off");','veilEl.style.display="none";')
            if mode=='nofont':code=code.replace('</head>','<style>*{font-family:Microsoft YaHei!important}</style></head>')
            if mode=='nocontrol':code=code.replace('new MutationObserver(syncFocus)','new MutationObserver(()=>{})')
            if mode=='stay':code=code.replace('frameEl.classList.remove("cover-mode", "hall-mode");','void 0;').replace('veilEl.classList.add("off");','void 0;')
            if mode=='unblock':code=code.replace('tryStartMusic(false);','setTimeout(()=>tryStartMusic(false),900);')
            if mode=='postpone':code=code.replace('        begin();\n        fallbackTimer', '        setTimeout(begin,570);\n        fallbackTimer')
            if mode.startswith('lag'):code=code.replace('        begin();\n        fallbackTimer', '        setTimeout(begin,'+mode[3:]+');\n        fallbackTimer')
            if mode=='normgl':code=code.replace('desynchronized: true','desynchronized: false')
            p.route('**/index.html',lambda r:r.fulfill(status=200,content_type='text/html; charset=utf-8',body=code))
        p.goto((base/'web/index.html').as_uri())
        if mode=='solo':p.evaluate("document.body.replaceChildren(cinematicVideo);cinematicVideo.style.opacity=1")
        if mode=='blit':p.add_style_tag(content='#cinematicVideo{display:none!important}')
        if mode=='stageOnly':
            p.evaluate('''()=>{let v=cinematicVideo;document.getElementById("frame").classList.add("cinematic-mode","cinematic-video-mode");}''')
        if mode=='xwarm':
            p.evaluate('''async()=>{let v=cinematicVideo,f=document.getElementById("frame");
              f.classList.remove("cover-mode");f.classList.add("cinematic-mode","cinematic-video-mode");await v.play();await new Promise(r=>setTimeout(r,1720));v.pause();v.currentTime=0;
              f.classList.remove("cinematic-mode","cinematic-video-mode");f.classList.add("cover-mode")}''')
        if mode=='delay':
            p.wait_for_timeout(3400)
        if mode=='primed':
            p.evaluate('''async()=>{let v=cinematicVideo;v.style.opacity='.1';await v.play();await new Promise(r=>setTimeout(r,1610));v.pause();v.currentTime=0;v.style.opacity=''}''')
        if mode in ('show','underlay','wash','playwarm','first'):
            p.add_style_tag(content={
              'show':'#frame.cover-mode #cinematicVideo{opacity:1!important}',
              'underlay':'#frame.cover-mode #cinematicVideo{opacity:1!important}#frame.cover-mode #stage{z-index:2}',
              'wash':'#frame.cover-mode #cinematicVideo{opacity:.002!important}',
              'playwarm':'#frame.cover-mode #cinematicVideo{opacity:.005!important}',
              'first':'#frame.cover-mode #cinematicVideo{opacity:1!important;filter:none}#frame.cover-mode #stage{opacity:.1}'
            }[mode])
        if mode=='manual':p.evaluate('''()=>{let el=cinematicVideo; el.style.opacity="1";el.style.transition="none";el.replaceWith(el.cloneNode(true))}''')
        p.wait_for_function('()=>cinematicVideo.readyState>1')
        p.wait_for_timeout(680)
        if mode=='reduce':p.add_style_tag(content='*{backdrop-filter:none!important;filter:none!important;transition:none!important}#snow{display:none!important}')
        if mode=='clear':p.add_style_tag(content='#frame *{backdrop-filter:none!important}')
        if mode=='nosnow':p.add_style_tag(content='#snow{display:none!important}')
        if mode in ('predecode','playwarm','first'):
            p.evaluate('''async()=>{let v=cinematicVideo;await v.play();await new Promise(r=>setTimeout(r,510));v.pause();v.currentTime=0}''')
            p.wait_for_timeout(240)
        if mode=='lazy':p.evaluate('()=>{window.AudioContext=undefined;window.webkitAudioContext=undefined}')
        if mode=='silent':p.evaluate('()=>{audio.play=()=>Promise.resolve();window.AudioContext=undefined;window.webkitAudioContext=undefined}')
        if mode=='nocaptions':p.add_style_tag(content='#top,#cinematicBar{display:none!important}')
        if mode=='warm':p.evaluate('''()=>{let x=new AudioContext();window._x=x}''');p.wait_for_timeout(700)
        p.evaluate('''()=>{
           window.rep=[];window.zero=performance.now();window.st=0;window.dr=0;
           new PerformanceObserver(e=>{for(let a of e.getEntries())rep.push(['LT',Math.round(a.startTime-zero),Math.round(a.duration)])}).observe({type:'longtask'});
           let v=cinematicVideo;
           for (let e of ['playing','canplay','waiting','pause','play','seeking','seeked','stalled'])v.addEventListener(e,()=>rep.push([e,Math.round(performance.now()-zero),v.currentTime]));
           function check(t){
             let q=v.getVideoPlaybackQuality();if((st&&t-st>33)||q.droppedVideoFrames>dr)rep.push([Math.round(t-zero),Math.round(t-st),Math.round(v.currentTime*1000),q.droppedVideoFrames,q.totalVideoFrames]);
             st=t;dr=q.droppedVideoFrames;
             if(t-zero<4560)requestAnimationFrame(check)
           }
           requestAnimationFrame(check);
        }''')
        if mode in ('solo','stageOnly'):p.evaluate('cinematicVideo.play()')
        elif mode=='js':p.evaluate('document.getElementById("enter").click()')
        elif mode=='mouse':
            a=p.locator('#enter').bounding_box();p.mouse.click(a['x']+a['width']*.45,a['y']+a['height']*.5)
        elif mode=='keys':
            p.locator('#enter').focus();p.keyboard.press('Enter')
        else:p.click('#enter')
        p.wait_for_timeout(2360)
        print(mode,p.evaluate('[document.getElementById("cinematicVideo").currentTime,rep.slice(-4)]'),flush=True)
        b.close()

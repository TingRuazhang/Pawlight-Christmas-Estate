"""Measure animation callbacks and actual video frames separately. No screenshots
during a timed pass. The display/compositor/device still determines presentation."""
from pathlib import Path
import json,sys,statistics
from playwright.sync_api import sync_playwright
base=Path(__file__).resolve().parents[2]
out=base/'tests/winter'
uri=(base/'web/index.html').as_uri()
probes={}
with sync_playwright() as pp:
    errors=[]
    b=pp.chromium.launch(channel='chrome',headless=True,args=['--disable-background-timer-throttling','--disable-renderer-backgrounding','--disable-backgrounding-occluded-windows'])
    p=b.new_page(viewport={'width':1920,'height':1080},offline=True)
    p.set_default_timeout(25000)
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.on('console',lambda e:errors.append(str(e.text)[:175]) if e.type in ('error','warning') else None)
    def test(name,sel,ms):
        vals=p.evaluate('''async ([sel,millis])=>{
          const video=document.querySelector(sel);
          if(!video)throw Error('Missing '+sel);
          let elapsed=[],last=0,steps=[],callback;
          const before=video.getVideoPlaybackQuality();
          const t0=performance.now();
          const set=(t,meta)=>{steps.push([meta.mediaTime,meta.presentedFrames]);callback=video.requestVideoFrameCallback(set)};
          callback=video.requestVideoFrameCallback(set);
          await new Promise(resolve=>{
            const frame=t=>{if(last)elapsed.push(t-last);last=t;
              if(t-t0>=millis||(sel==='#cinematicVideo'&&video.ended))resolve();else requestAnimationFrame(frame)};
            requestAnimationFrame(frame);
          });
          video.cancelVideoFrameCallback(callback);
          const after=video.getVideoPlaybackQuality();
          return [elapsed,steps.length,after.totalVideoFrames-before.totalVideoFrames,
          after.droppedVideoFrames-before.droppedVideoFrames,video.currentTime,video.currentSrc.split('/').pop(),
          video.videoWidth,video.videoHeight];
        }''',[sel,ms])
        elapsed=vals[0]
        a=dict(callback_fps=round(1000*len(elapsed)/sum(elapsed),2),median_ms=round(statistics.median(elapsed),2),p95_ms=round(sorted(elapsed)[int(.95*len(elapsed))],2),worst_ms=round(max(elapsed),2),callbacks=vals[1],video_frames=vals[2],dropped=vals[3],time=vals[4],source=vals[5],size=vals[6:])
        probes[name]=a
        print(name,a,flush=True)
    try:
        p.goto(sys.argv[1] if len(sys.argv)>1 and sys.argv[1].startswith('file:') else uri)
        p.wait_for_function('()=>cinematicVideo.readyState>=2')
        p.wait_for_timeout(480);p.click('#enter');p.wait_for_function('()=>!cinematicVideo.paused')
        test('arrival','#cinematicVideo',14600)
        p.wait_for_selector('#hall.on')
        p.wait_for_timeout(790);test('hall','#hearthMovie',4500)
        if 'full' in sys.argv:
            p.click('#boxHotspot_0');test('bear','#giftMovie',3520);p.click('#back')
            p.click('#room-yard-entry');p.wait_for_selector('.at-yard .tour-pin')
            p.click('.tour-pin');test('roll0','.tour-film',1340);p.wait_for_timeout(660)
            p.click('.tour-pin');test('roll1','.tour-film',1210);p.wait_for_timeout(750)
            p.keyboard.press('m');p.click('#route-station');p.wait_for_selector('.engine-pin');p.click('.engine-pin')
            test('train','.tour-film',11750)
            p.keyboard.press('m');p.click('#route-lake');p.wait_for_selector('.tour-film');p.wait_for_timeout(420)
            test('lake','.tour-film',5400)
            p.keyboard.press('m');p.click('#route-gala');p.wait_for_selector('.tour-film')
            p.get_by_role('button',name='放飞星灯').click();test('fair','.tour-film',6490)
            p.keyboard.press('Escape')
            if p.evaluate('WINTER_FILMS.includes("chimes")'):
                p.click('#newYearClock');p.wait_for_function('()=>clockFilm.readyState>=2')
                p.click('#startClock');p.wait_for_selector('#carillon.projecting')
                test('clock','#clockFilm',9300)
                assert p.locator('#carillon.projecting').count()
                p.click('#skipClock')
            else:p.click('#wishbtn')
            test('midnight','#wishMovie',12920)
        assert not errors,errors
    finally:
        probes['browser']=b.version;probes['errors']=errors
        (out/('rates_full.json' if 'full' in sys.argv else 'rates_build.json')).write_text(json.dumps(probes,indent=2,ensure_ascii=False),encoding='utf8')
        b.close()

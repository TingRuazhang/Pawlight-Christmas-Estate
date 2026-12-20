"""Offline window writing, unaltered pointer events, download/reopen of the standalone card."""
from pathlib import Path
import math,sys,hashlib,json,time,re
from playwright.sync_api import sync_playwright
from PIL import Image,ImageStat
base=Path(__file__).resolve().parents[2];out=base/'tests/winter/frost';out.mkdir(exist_ok=True)
entry=next((k for k in sys.argv if k.startswith('file:')),(base/'web/index.html').as_uri())
with sync_playwright() as pp:
    errors=[];blocked=[]
    browser=pp.chromium.launch(channel='chrome',headless=True)
    ctx=browser.new_context(viewport={'width':1920,'height':1080},offline=True,accept_downloads=True,has_touch=True)
    def watch(p):
        p.set_default_timeout(14500)
        p.on('pageerror',lambda e: errors.append(str(e)))
        p.on('console',lambda e:errors.append(str(e.text)[:240]) if e.type in ('error','warning') else None)
        p.on('request',lambda r: blocked.append(r.url[:145]) if r.url.startswith(('http://','https://')) else None)
        return p
    p=watch(ctx.new_page())
    def snap(key,z=310,o=None):
        p.wait_for_timeout(z)
        (o or p).screenshot(path=str(out/(key+'.jpg')),type='jpeg',quality=96)
        print(key,errors,blocked,flush=True)
    def download(button,file):
        p.click('#fogSave')
        with p.expect_download(timeout=25000) as ev:p.click(button)
        path=out/file
        ev.value.save_as(path)
        assert not ev.value.failure()
        print('Saved',ev.value.suggested_filename,path.stat().st_size,flush=True)
        return path
    def measure():
        return p.evaluate('''() => {
            const c=document.querySelector('#glassRoom .mist-playfield canvas:nth-child(3)');
            const copy=document.createElement('canvas');copy.width=1420;copy.height=704;
            const g=copy.getContext('2d',{willReadFrequently:true});g.drawImage(c,-240,-110);
            const v=g.getImageData(0,0,1420,704).data;
            let ink=0;
            for(let i=3;i<v.length;i+=4) if(v[i]<125)ink++;
            return ink;
        }''')
    def panels(width):
        h=round(width*9/16)
        p.set_viewport_size(dict(width=width,height=h))
        p.wait_for_timeout(175)
        return p.evaluate('''q=>{
          let rects=[...document.querySelectorAll(q)].filter(x=>x.offsetWidth>0).map(x=>x.getBoundingClientRect());
          const bad=rects.filter(x=>x.left<-1||x.right>innerWidth+1||x.bottom>innerHeight+1||x.top<-1);
          for(let i=0;i<rects.length;i++)for(let j=i+1;j<rects.length;j++){
            const l=rects[i],r=rects[j];
            if(Math.min(l.bottom,r.bottom)>Math.max(l.top,r.top)+.5&&Math.min(l.right,r.right)>Math.max(l.left,r.left)+.5)bad.push([i,j]);
          }return bad;
        }''','''#glassRoom button,#glassRoom #fogHint,#roomPortal.is-map button,#roomPortal.is-map .atlas-head h2''')
    try:
        p.goto(entry);p.wait_for_selector('#enter')
        assert p.locator('#windowSeat:visible').count()==0 or p.evaluate('windowSeat.closest("[inert]")!==null')
        p.click('#enter');p.click('#skipCine');p.wait_for_selector('#hall.on')
        p.hover('#windowSeat');snap('entry')
        p.click('#windowSeat');p.wait_for_selector('#glassRoom:not([hidden])')
        snap('window',650);assert measure()==0
        p.click('#fogDesign');snap('design')
        p.click('[data-trace=heart]');p.wait_for_function('fogPlay.getAttribute("aria-pressed")==="true"')
        snap('heart_motion',780)
        p.wait_for_function('fogPlay.getAttribute("aria-pressed")==="false"')
        snap('heart');value=measure();assert value>39000,value
        picture=download('#fogPrint','heart.png')
        standalone=download('#fogSend','heart.html')
        assert Image.open(picture).size==(1920,1080)
        assert 'http://' not in standalone.read_text(encoding='utf-8')
        q=watch(ctx.new_page());q.goto(standalone.as_uri())
        q.wait_for_selector('#painting canvas');snap('card_start',900,q)
        q.wait_for_selector('#again');snap('card_done',450,q)
        assert q.locator('#quote').text_content()=='好好吃饭，好好睡觉，好好爱自己。'
        assert q.evaluate('document.images.length===2&&[...document.images].every(x=>x.src.startsWith("data:image/"))')
        q.click('#again');assert q.locator('#again').is_hidden();q.close();p.bring_to_front()
        for i in [1,2,0]:
            p.click('#fogView');p.wait_for_function('glassRoom.dataset.view==="'+str(i)+'"')
            snap('view'+str(i),220)
            assert abs(measure()-value)<81
        p.click('#fogUndo');assert measure()==0
        # A visitor writes a large freehand flourish, followed by a touch stroke.
        p.mouse.move(453,471);p.mouse.down()
        for i in range(89):
            t=i/88;p.mouse.move(453+957*t,471+math.sin(13*t)*144)
        p.mouse.up()
        a=measure()
        assert a>27000 and p.locator('#glassRoom').get_attribute('data-pieces')=='1',a
        session=ctx.new_cdp_session(p)
        for i in range(24):
            session.send('Input.dispatchTouchEvent',{'type':'touchStart' if not i else 'touchMove','touchPoints':[{'x':650+i*29,'y':688+i*.79,'id':1}]})
        session.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
        b=measure();assert b>a+17200 and p.locator('#glassRoom').get_attribute('data-pieces')=='2',(a,b)
        snap('ink')
        personal=download('#fogSend','ink.html')
        p.keyboard.press('Control+z')
        assert abs(measure()-a)<356
        p.click('#fogPlay');p.wait_for_function('fogPlay.getAttribute("aria-pressed")==="false"')
        assert abs(measure()-a)<356
        p.click('#fogExit');p.wait_for_selector('#glassRoom[hidden]',state='attached')
        assert not p.locator('.mist-stage').count()
        p.click('#estateMap');p.wait_for_selector('#route-window')
        for u in [1920,1240,880,640,420]:
            err=panels(u);snap('map'+str(u),300);assert not err,err
        p.click('#route-window');p.wait_for_selector('#glassRoom:not([hidden])')
        assert abs(measure()-a)<356
        p.click('#fogClear')
        p.emulate_media(reduced_motion='reduce')
        for trace in ['year','tree']:
            p.click('#fogDesign');p.click('[data-trace='+trace+']');assert measure()>25500
            snap('small_'+trace,270)
            p.click('#fogClear')
        for u in [420,670,800,1024,1920]:
            err=panels(u);assert not err,(u,err)
        p.click('#fogDesign');p.click('[data-trace=year]')
        snap('year');p.click('#fogSave');p.keyboard.press('Escape')
        assert p.locator('#glassRoom').is_visible()
        p.keyboard.press('Escape');p.wait_for_selector('#glassRoom',state='hidden')
        p.click('#restart');p.wait_for_selector('#enter');p.click('#enter');p.click('#skipCine')
        p.click('#windowSeat');p.wait_for_selector('#glassRoom:not([hidden])')
        assert measure()==0
        p.click('#fogExit')
        assert not errors and not blocked,(errors,blocked)
        if 'publish' in sys.argv:
            (base/'dist/雾窗手笺·写给你.html').write_bytes(standalone.read_bytes())
            (base/'dist/纪念图/雾窗里的心愿.png').write_bytes(picture.read_bytes())
        print('Verified glass, 3 vistas, true mouse and touch, undo and replay, independent gifts',a,b,value)
    except Exception:
        snap('issue',30);raise
    finally:
        browser.close()


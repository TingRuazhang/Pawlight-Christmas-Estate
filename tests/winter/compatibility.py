"""Cold-start the real entry in an offline context. Includes a deliberate
rejection of video.play to exercise the still path without console errors.
Usage: compatibility.py <optional file://> native [vp9 still]"""
from pathlib import Path
import sys,json,time
from playwright.sync_api import sync_playwright
from PIL import Image,ImageStat
from io import BytesIO
P=Path(__file__).resolve().parents[2];out=P/'tests/winter'
uri=next((k for k in sys.argv[1:] if k.startswith('file:')),(out/'portable/打开圣诞庄园.html').as_uri())
modes=[n for n in sys.argv[1:] if n in ['vp9','still','native','blocked']] or ['native','vp9','still']
report={}
with sync_playwright() as pw:
    b=pw.chromium.launch(channel='msedge' if 'edge' in sys.argv else 'chrome',headless=True,args=['--disable-renderer-backgrounding','--disable-background-timer-throttling'])
    for mode in modes:
        errors=[];blocked=[];imgs=[];remote=[]
        ctx=b.new_context(viewport=dict(width=1920,height=1080),offline=True)
        p=ctx.new_page()
        p.set_default_timeout(18100)
        if mode=='vp9':
            p.add_init_script('''{
              const normal=HTMLMediaElement.prototype.canPlayType;
              HTMLMediaElement.prototype.canPlayType=function(t){return /mp4|avc/i.test(t)?'':normal.call(this,t)};
            }''')
        if mode=='still':
            p.add_init_script('''{
              HTMLVideoElement.prototype.play=function(){return Promise.reject(new Error("no decoder"))};
            }''')
        if mode=='blocked':
            p.route('**/arrival.mp4',lambda r:r.abort())
            p.route('**/star.m4a',lambda r:r.abort())
        p.on('console',lambda e: errors.append(e.text[:180]) if e.type in ['error','warning'] and not (mode=='blocked' and e.type=='error' and 'net::ERR_FAILED' in e.text) else None)
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('requestfailed',lambda e:blocked.append((e.url,e.failure)) if e.failure!='net::ERR_ABORTED' and not (mode=='blocked' and e.url.endswith(('arrival.mp4','star.m4a'))) else None)
        p.on('request',lambda e:remote.append(e.url) if not e.url.startswith(('file:','data:','blob:')) else None)
        def snap(name,ms):
            p.wait_for_timeout(ms)
            src=p.screenshot(type='jpeg',quality=94)
            im=Image.open(BytesIO(src)).convert('L').resize((256,144))
            v=ImageStat.Stat(im);imgs.append((name,round(v.mean[0],1),round(v.stddev[0],2)))
            assert v.mean[0]>20 and v.stddev[0]>18,imgs
            (out/'walk'/('compat_'+mode+'_'+name+'.jpg')).write_bytes(src)
        try:
            p.goto(uri,wait_until='domcontentloaded')
            snap('cold',468);p.click('#enter')
            snap('threshold',1200)
            if mode=='still':
                snap('stills',2080);p.wait_for_selector('#hall.on')
            else:
                p.wait_for_function('()=>cinematicVideo.currentTime>.61')
                assert p.evaluate('cinematicVideo.currentSrc.endsWith("arrival.'+('webm' if mode in ['vp9','blocked'] else 'mp4')+'")')
                snap('travel',531)
                p.click('#skipCine');p.wait_for_selector('#hall.on')
            snap('hall',523)
            assert p.evaluate('audio.currentTime>.09')
            source,volume=p.evaluate('[audio.currentSrc,audio.volume]')
            if mode=='blocked':assert source.endswith('star.webm'),source
            assert abs(volume-10**(-(2 if source.endswith('.webm') else 3.2)/20))<.001,(volume,source)
            p.click('#boxHotspot_0');snap('bear',2205 if mode!='still' else 801)
            if mode=='vp9':assert p.evaluate('giftMovie.currentSrc.endsWith("gift0.webm") && hearthMovie.currentSrc.endsWith("hearth.webm")')
            p.click('#back');snap('seat',732)
            if p.evaluate('WINTER_FILMS.includes("chimes")'):
                p.click('#newYearClock');p.wait_for_selector('#clockWish')
                p.wait_for_function('clockFilm.readyState>=2');p.click('#startClock')
                snap('flip',840)
                assert p.evaluate('carillon.classList.contains("projecting")')==(mode!='still')
                if mode=='vp9':assert p.evaluate('clockFilm.currentSrc.endsWith("chimes.webm")')
                p.keyboard.press('Escape')
                assert p.evaluate('carillon.hidden && clockFilm.paused')
            p.click('#boxHotspot_4')
            # With video denied the envelope goes straight to the open
            # position and auto-unseals after 900ms. Check that path too.
            if mode!='still':p.click('#openLetterFromGift')
            p.wait_for_selector('#letter.on')
            assert not p.locator('#result.on').count()
            p.click('#letterToWish');snap('fireworks',1257)
            if mode=='vp9':assert p.evaluate('wishMovie.currentSrc.endsWith("fireworks.webm")')
            p.click('#skyGlobe');p.wait_for_selector('#snowglobe')
            if p.locator('#glassSkip').is_visible():p.click('#glassSkip')
            p.wait_for_selector('#snowglobe.settled');snap('globe',1828)
            p.keyboard.press('Escape');p.keyboard.press('Escape')
            p.click('#restart');p.wait_for_selector('#enter');snap('restart',563)
            assert p.evaluate('document.querySelector("#frame").classList.contains("cover-mode")')
            assert not errors and not blocked and not remote,(errors,blocked,remote)
            report[mode]=dict(screens=imgs,errors=errors,failed=blocked,external=remote,music=source.split('/')[-1],level=volume)
            print('PASS',mode,imgs,flush=True)
        except Exception:
            print('FAIL',mode,imgs,errors,blocked,remote,flush=True)
            p.screenshot(path=str(out/'walk'/'compat_fail.jpg'),type='jpeg',quality=95)
            raise
        finally:ctx.close()
    b.close()
(out/('edge_report.json' if 'edge' in sys.argv else 'compat_report.json')).write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')


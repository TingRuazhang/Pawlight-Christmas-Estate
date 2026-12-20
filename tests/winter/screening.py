from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image,ImageStat
import sys,json,time
base=Path(__file__).resolve().parents[2];dist=base/'dist'
checks=base/'tests/winter'
out=checks/'screening';out.mkdir(exist_ok=True,parents=True)
study='layout' in sys.argv
uri=next((x for x in sys.argv if x.startswith('file:')),((checks if study else dist)/'圣诞庄园·放映厅.html').as_uri())
errors=[];blocked=[];log=[]
with sync_playwright() as pp:
    b=pp.chromium.launch(channel='chrome',headless=True)
    p=b.new_page(viewport=dict(width=1920,height=1080),offline=True,accept_downloads=True)
    p.on('console',lambda msg:errors.append(str(msg.text)[:240]) if msg.type in ['error','warning'] else None)
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.on('requestfailed',lambda r: blocked.append([r.url[:136],r.failure]) if r.failure!='net::ERR_ABORTED' else None)
    p.on('request',lambda r:blocked.append(r.url[:145]) if r.url.startswith(('http:','https:')) else None)
    p.set_default_timeout(12000)
    def snap(k,d=350):
        p.wait_for_timeout(d);p.screenshot(path=str(out/(k+'.jpg')),type='jpeg',quality=95,full_page=True)
    def watch(k):
        p.wait_for_function('()=>film.currentTime>.13 && !film.paused && film.readyState>=2')
        p.wait_for_timeout(215)
        info=p.evaluate('[film.videoWidth,film.videoHeight,film.duration,film.currentTime,film.currentSrc.split("/").pop()]')
        log.append([k,*info]);print(k,*info[:4],flush=True);assert info[:2]==[1920,1080]
    try:
        p.goto(uri);p.evaluate("document.fonts.ready")
        p.wait_for_function('()=>[...document.images].filter(a=>a.hasAttribute("src")).every(a=>a.complete && a.naturalWidth>0)')
        for k,w,h in [('wide',1920,1080),('laptop',1366,768),('phone',412,892),('tablet',900,760),('low',1300,620)]:
            p.set_viewport_size(dict(width=w,height=h));snap(k)
            info=p.evaluate('''() => {let t=screen;const r=document.querySelector('.screen').getBoundingClientRect();
            return [innerWidth,innerHeight,document.documentElement.scrollWidth,document.documentElement.scrollHeight,r.width/r.height,Array.from(document.querySelectorAll('#titles button,.postage')).filter(e=>e.scrollWidth-e.clientWidth>3).map(e=>e.innerText)]}''')
            print(k,info,flush=True)
            assert info[0]==info[2] and abs(info[4]-16/9)<.001 and not info[5],info
            if w/h>1.3:assert info[3]<=info[1]+1
        p.set_viewport_size(dict(width=1920,height=1080))
        n=p.locator('#titles button').count()
        if 'full' in sys.argv:assert n==5 and p.is_visible('#zip')
        if 'collection' in sys.argv:assert n==5 and not p.is_visible('#zip')
        for idx in ([n-1] if study else range(n)):
            p.locator('#titles button').nth(idx).click();watch(idx)
            label=p.locator('#titles button b').nth(idx).text_content()
            trim={'星夜典藏版':3.2,'星夜精剪':1.1,'为你亮灯':.1,'零点见':.2,'五份礼物':.7}[label]
            assert abs(p.evaluate('film.volume')-10**(-trim/20))<.001,label
            if idx==0:
                snap('playing')
                if p.is_visible('#clean'):
                    p.evaluate('film.currentTime=63')
                    p.wait_for_timeout(462)
                    p.click('#clean');watch('clean')
                    assert p.evaluate("film.currentTime>62.9")
                    p.click('#clean');watch('captions')
                    assert p.evaluate("film.currentTime>62.9")
            p.locator('#chapters button').last.click();p.wait_for_timeout(524)
            assert p.evaluate('film.currentTime>film.duration*.53')
        if not study:
            p.evaluate('film.volume=.354')
            p.locator('#titles button').first.click();watch('volume')
            assert abs(p.evaluate('film.volume')-.354)<.001
        p.click('.collection button');p.wait_for_selector('#folio[open]')
        snap('letter')
        p.keyboard.press('ArrowRight');p.wait_for_function('()=>printName.innerText.includes("驯鹿")');snap('reindeer')
        with p.expect_download() as ev:p.click('#keep')
        assert ev.value.suggested_filename=='驯鹿飞过庄园.png'
        assert ev.value.path().read_bytes()==(dist/'纪念图'/ev.value.suggested_filename).read_bytes()
        p.press('#keep','Escape');p.wait_for_selector('#folio[open]',state='hidden')
        assert p.locator('.collection a').count()==3
        for i in [0,1,2]:
            p.locator('.collection a').nth(i).click()
            p.wait_for_url('**/*.html')
            if i==2:
                p.wait_for_selector('#again')
                assert p.locator('#quote').text_content()=='好好吃饭，好好睡觉，好好爱自己。'
            p.wait_for_timeout(900)
            p.goto(uri)
        p.click('#enter');p.wait_for_selector('#enter')
        assert p.locator('#cinematicVideo').count()==1
        if 'collection' in sys.argv or 'sample' in sys.argv:
            assert p.evaluate('document.documentElement.dataset.edition==="portable"')
            p.click('#enter');p.wait_for_function('cinematicVideo.currentTime>.21')
            p.click('#skipCine');p.wait_for_selector('#hall.on')
            p.click('#newYearClock');p.wait_for_selector('#clockWish')
            p.fill('#clockWish','年年相见');p.click('#startClock');p.click('#skipClock')
            p.wait_for_selector('#wish.on')
            assert p.locator('#skyWishText').text_content()=='年年相见'
        assert not errors and not blocked,(errors,blocked)
        (out/'results.json').write_text(json.dumps(dict(videos=log,errors=errors,failed=blocked),ensure_ascii=False,indent=2),encoding='utf8')
        print('ok',n,uri)
    except Exception:
        snap('failed');print('errors',errors,blocked);raise
    finally:b.close()

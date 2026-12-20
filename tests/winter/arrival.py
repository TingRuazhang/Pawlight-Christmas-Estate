from pathlib import Path
from playwright.sync_api import sync_playwright
import time,sys,json
from PIL import Image,ImageStat,ImageChops
from io import BytesIO
base=Path(__file__).resolve().parents[2]
out=base/'tests/winter/arrival'
out.mkdir(parents=True,exist_ok=True)
uri=(base/'web/index.html').as_uri()
with sync_playwright() as pp:
    errors=[];blocked=[];stats=[]
    b=pp.chromium.launch(channel='chrome',headless=True,args=['--disable-background-timer-throttling','--disable-renderer-backgrounding'])
    p=b.new_page(viewport={'width':1920,'height':1080},offline=True)
    p.set_default_timeout(12000)
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.on('console',lambda e:errors.append(str(e.text)[:175]) if e.type in ('error','warning') else None)
    p.on('requestfailed',lambda r: blocked.append([r.url,r.failure]) if r.failure!='net::ERR_ABORTED' else None)
    old=None
    def snap(k,d=0):
        global old
        if d:p.wait_for_timeout(d)
        encoded=p.screenshot(path=str(out/(k+'.jpg')),type='jpeg',quality=94)
        im=Image.open(BytesIO(encoded)).convert('L').resize((320,180))
        mean=ImageStat.Stat(im).mean[0]
        delta=0 if old is None else ImageStat.Stat(ImageChops.difference(im,old)).mean[0]
        item=[k,round(mean,2),round(delta,2),*p.evaluate('[frameElement?.className||document.querySelector("#frame").className,cinematicVideo.currentTime,cinematicVideo.getVideoPlaybackQuality().droppedVideoFrames,cinematicVideo.getVideoPlaybackQuality().totalVideoFrames]')]
        old=im;stats.append(item)
        assert mean>18,item
    try:
        p.goto(sys.argv[1] if len(sys.argv)>1 else uri)
        snap('cover',530)
        p.click('#enter');start=time.monotonic()
        for i,at in enumerate([0,.31,1.52,3.8,5.99,6.20,7.32,8.35,8.57,9.3,11.72,13.34,14.68,15.10,15.72]):
            p.wait_for_timeout(max(1,1000*(at-time.monotonic()+start)));snap('motion%02d'%i)
        p.wait_for_selector('#hall.on')
        assert p.locator('.frame-hotspot').count()==8
        assert p.evaluate('cinematicVideo.currentSrc.endsWith("/winter/arrival.mp4")')
        assert p.evaluate('document.querySelector("audio").currentTime>1')
        p.click('#boxHotspot_0');snap('teddy',2810);p.click('#back');snap('rest',731)
        p.click('#restart');snap('replay',590)
        p.click('#enter');p.click('#skipCine');p.wait_for_selector('#hall.on')
        assert p.locator('#boxHotspot_0').is_visible()
        assert not p.locator('#placedHotspot_0').is_visible()
        print('arrival samples',stats[0],stats[1],stats[-6],stats[-5],flush=True)
        assert not errors and not blocked,(errors,blocked)
    finally:
        (out/'results.json').write_text(json.dumps(dict(samples=stats,errors=errors,blocked=blocked),ensure_ascii=False,indent=2),encoding='utf8')
        b.close()


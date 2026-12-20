from pathlib import Path
import sys,time,json
from playwright.sync_api import sync_playwright
base=Path(__file__).resolve().parents[2]
out=base/'tests/winter/walk'
uri=(base/'web/index.html').as_uri()
with sync_playwright() as pp:
    errors=[]
    b=pp.chromium.launch(channel='chrome',headless=True,args=['--disable-background-timer-throttling','--disable-renderer-backgrounding']+(['--disable-webgl'] if 'software' in sys.argv else []))
    p=b.new_page(viewport={'width':1920,'height':1080},offline=True)
    p.set_default_timeout(9100)
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.on('console',lambda e:errors.append(str(e.text)[:175]) if e.type in ('error','warning') else None)
    def snap(k,d=0):
        if d:p.wait_for_timeout(d)
        p.screenshot(path=str(out/(k+'.jpg')),type='jpeg',quality=96)
        print(k,p.evaluate('[wishcanvas.dataset.driver,wishMovie.currentTime,skyDedication.style.opacity,silentRoof.naturalWidth]'),errors,flush=True)
    try:
        p.goto(sys.argv[1] if len(sys.argv)>1 and sys.argv[1]!='software' else uri)
        p.click('#enter');p.click('#skipCine');p.wait_for_selector('#hall.on')
        p.click('#wishbtn');start=time.monotonic()
        for name,at in [('fanfare',1.68),('rides_up',4.39),('newyear',6.63),('tail',9.83)]:
            p.wait_for_timeout(max(1,1000*(at-time.monotonic()+start)));snap(name)
        p.click('#writeWish');p.fill('#personalWish','愿明年还能和你，一起看雪。');p.press('#personalWish','Enter')
        p.click('#skyToggle');assert p.locator('#wish.quiet').count()
        p.wait_for_function('()=>Number(skyDedication.style.opacity)>.93')
        snap('quiet',315)
        p.mouse.click(415,270);p.mouse.click(1500,245);snap('manual_salute',1080)
        p.keyboard.press('Escape');assert not p.locator('#wish.quiet').count()
        p.set_viewport_size(dict(width=768,height=432));snap('wish_small',314)
        p.click('#writeWish');snap('wish_small_input',417)
        p.keyboard.press('Escape');p.keyboard.press('Escape');p.wait_for_timeout(650)
        assert not p.locator('#wish.on').count()
        assert p.locator('#estateMap').is_visible()
        assert not errors,errors
    except Exception:
        snap('newyear_error');raise
    finally:b.close()


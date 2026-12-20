from pathlib import Path
import sys
from playwright.sync_api import sync_playwright
base=Path(__file__).resolve().parents[2]
out=base/'tests/winter/walk'
uri=(base/'web/index.html').as_uri()
with sync_playwright() as pp:
    errors=[]
    b=pp.chromium.launch(channel='chrome',headless=True)
    p=b.new_page(viewport={'width':1920,'height':1080},offline=True)
    p.set_default_timeout(9100)
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.on('console',lambda e:errors.append(str(e.text)[:125]) if e.type in ('error','warning') else None)
    def snap(k,d=390):
        p.wait_for_timeout(d);p.screenshot(path=str(out/(k+'.jpg')),type='jpeg',quality=95)
        print(k,'ok',errors,flush=True)
    try:
        p.goto(sys.argv[1] if len(sys.argv)>1 else uri)
        p.click('#enter');p.click('#skipCine');p.wait_for_selector('#hall.on')
        p.click('#estateMap');snap('map6')
        p.click('#route-gala');snap('gala')
        p.get_by_role('button',name='放飞星灯').click();snap('glow',2710)
        p.get_by_role('button',name='寄明信片').click();snap('gala_post',1060)
        assert p.locator('#postViews button').count()==10
        p.keyboard.press('Escape')
        if p.evaluate('["flight","fair","pavilion","skate","wheel"].every(k=>WINTER_FILMS.includes(k))'):
            p.click('#gala-tour');p.wait_for_selector('.on-ride');snap('inflight',1840)
            p.wait_for_selector('#gala-tour',timeout=20800)
            assert p.locator('.ride-pin.ridden').count()==4
            snap('rides',2400);p.click('#ride-wheel');p.wait_for_timeout(580);p.click('#exitRide');p.wait_for_timeout(880)
            assert p.evaluate('document.querySelector(".tour-film").currentSrc.endsWith("/fair.mp4")')
            p.click('#ride-skate');p.wait_for_timeout(430);p.keyboard.press('m')
        else:p.click('#ride-wheel');p.wait_for_timeout(145);p.keyboard.press('m')
        p.wait_for_selector('#route-gala')
        p.set_viewport_size(dict(width=768,height=432));snap('gala_mapSmall')
        p.click('#route-gala');snap('gala_small')
        p.keyboard.press('Escape');p.wait_for_timeout(430)
        assert not p.locator('#roomPortal video').count()
        assert p.locator('#estateMap').is_visible()
        assert not errors,errors
    except Exception:
        snap('gala_error');raise
    finally:b.close()


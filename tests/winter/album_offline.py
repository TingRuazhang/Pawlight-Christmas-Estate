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
    p.set_default_timeout(8500)
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.on('console',lambda e:errors.append(str(e.text)[:125]) if e.type in ('error','warning') else None)
    def snap(k,d=390):
        p.wait_for_timeout(d);p.screenshot(path=str(out/(k+'.jpg')),type='jpeg',quality=95)
        print(k,'ok',errors,flush=True)
    try:
        p.goto(sys.argv[1] if len(sys.argv)>1 else uri)
        p.click('#enter');p.click('#skipCine');p.wait_for_selector('#hall.on')
        p.locator('.frame-hotspot').nth(0).click();snap('album_wide',670)
        for k in [1,2,3,4,5,6,7,0]:
            p.keyboard.press('ArrowRight')
            index=int(p.evaluate(f'window.ALBUM_LAYOUT.order[{k}]'))
            p.wait_for_function(f'()=>viewerImg.complete&&viewerImg.naturalWidth>550&&viewerImg.src.endsWith("user_{index:02}.png")')
            if k==2:snap('album_tall')
        p.click('#zoomPhoto');snap('album_zoom')
        p.keyboard.press('Escape');p.click('#albumPlay')
        if p.evaluate('WINTER_FILMS.includes("album")'):
            p.wait_for_function('()=>albumFilm.currentTime>.45');snap('album_book')
        else:snap('album_slides')
        p.keyboard.press('Escape')
        p.set_viewport_size({'width':800,'height':450});snap('album_small')
        p.keyboard.press('Escape')
        assert not p.locator('#photoViewer.on').count()
        p.set_viewport_size({'width':1536,'height':864});p.wait_for_timeout(280)
        p.locator('.frame-hotspot').nth(3).click()
        for k in range(13):p.keyboard.press('ArrowLeft')
        p.click('#viewerClose')
        p.wait_for_timeout(335)
        assert not p.locator('#photoViewer.on').count()
        assert p.locator('#estateMap').is_visible()
        assert not errors,errors
    except Exception:
        snap('album_error');raise
    finally:b.close()


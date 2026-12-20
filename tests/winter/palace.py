"""Unpackaged, portable and no-GL admission, including keyboard defaults."""
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright
from PIL import Image,ImageStat
base=Path(__file__).resolve().parents[2]
out=base/'tests/winter/walk';out.mkdir(exist_ok=True,parents=True)
uri=next((v for v in sys.argv if v.startswith('file:')),(base/'web/index.html').as_uri())
draft='draft' in sys.argv
with sync_playwright() as pp:
    errors=[]
    b=pp.chromium.launch(channel='chrome',headless=True)
    for mode in ('stage','paint'):
        p=b.new_page(viewport=dict(width=1920,height=1080),accept_downloads=True,offline=True)
        p.set_default_timeout(12000)
        if draft:p.add_init_script(path=str(base/'tests/winter/lights/draft-stock.js'))
        if mode=='paint':p.add_init_script('const gc=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(name,...args){if(name.includes("webgl"))return null;return gc.call(this,name,...args)};')
        p.on('console',lambda msg:errors.append(str(msg.text)[:240]) if msg.type in ['error','warning'] else print(msg.text[:600]) if msg.type=='info' and '花园' in msg.text else None)
        p.on('pageerror',lambda e: errors.append(str(e)))
        p.on('request',lambda r:errors.append(r.url[:188]) if r.url.startswith(('http:','https:')) else None)
        p.goto(uri)
        def snap(k,d=370):
            p.wait_for_timeout(d);target=out/('court_'+mode+'_'+k+'.jpg')
            p.screenshot(path=str(target),type='jpeg',quality=96)
            with Image.open(target) as im:
                mean=ImageStat.Stat(im.convert('L')).mean[0];assert mean>13
            print(k,round(mean,2),errors,flush=True)
        def fits():
            assert p.evaluate('''() => {
              const frame=document.querySelector('#roomPortal').getBoundingClientRect();
              return [...document.querySelectorAll('.tour-actions button,.tour-tools button,.tour-tray,.tour-message,#route-palace')].every(b=>{
                const q=b.getBoundingClientRect();
                return !q.width||(q.left>=frame.left-1&&q.right<=frame.right+1&&q.bottom<=frame.bottom+1);
              })
            }''')
        try:
            p.click('#enter');p.click('#skipCine');p.wait_for_selector('#hall.on')
            p.click('#estateMap');snap('map')
            p.click('#route-palace');p.wait_for_selector('#palaceShow')
            assert p.locator('.palace-canvas').get_attribute('data-mode')==mode
            fits();snap('garden',650)
            p.click('#palaceLight0');p.click('#palaceLight1');p.keyboard.press('3');snap('left',1360)
            p.click('#palaceLight3');p.click('#palaceLight4');p.click('#palaceColor')
            assert not p.locator('.palace-lamp:visible').count()
            snap('blue',1670);p.click('#palaceColor');snap('rose',850)
            p.click('#palacePost');p.wait_for_selector('#postDownload:enabled')
            assert p.locator('#postViews [aria-pressed=true]').get_attribute('data-view')=='palace'
            assert p.locator('#postViews button').count()==10
            snap('post');p.click('#deskExit');p.wait_for_timeout(360)
            for x in [420,768,1280]:
                p.set_viewport_size(dict(width=x,height=round(x*9/16)))
                snap('small'+str(x));fits()
            p.set_viewport_size(dict(width=1920,height=1080))
            p.click('#palaceReset');p.click('#palaceShow');p.click('#palaceHide');p.wait_for_selector('#palaceCurtain')
            snap('act',3020);p.click('#palaceCurtain');p.wait_for_selector('#palaceStop');p.keyboard.press('h')
            snap('ice',4850)
            if 'complete' in sys.argv and mode=='stage':
                snap('crimson',8300);snap('gold',7750)
                p.wait_for_selector('#palaceReset',timeout=12300)
                snap('bow');p.click('#palaceShow');p.click('#palaceHide')
            p.keyboard.press('m')
            p.wait_for_selector('#route-palace');p.wait_for_timeout(320)
            assert not p.locator('.palace-canvas').count()
            assert not p.evaluate('document.querySelector(".tour-tools").inert')
            p.keyboard.press('7');p.wait_for_selector('#palaceShow')
            p.click('#palaceShow');p.click('#palaceStop')
            p.click('.tour-actions [data-next="wish"]');p.wait_for_selector('#writeWish')
            p.click('#wishclose');p.wait_for_selector('#estateMap');p.click('#estateMap')
            p.set_viewport_size(dict(width=420,height=236));snap('tinyMap');fits()
            p.keyboard.press('Escape')
            assert not errors,errors
        except Exception:
            snap('error');print(errors);raise
        finally:p.close()
    b.close()

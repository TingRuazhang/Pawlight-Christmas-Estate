from pathlib import Path
import sys, hashlib
from playwright.sync_api import sync_playwright
from PIL import Image,ImageStat
base=Path(__file__).resolve().parents[2]
art=base/'tests/winter/walk'
uri=(base/'web/index.html').as_uri()
with sync_playwright() as pp:
    errors=[];paths=[];clips=[]
    b=pp.chromium.launch(channel='chrome',headless=True)
    p=b.new_page(viewport=dict(width=1920,height=1080),accept_downloads=True,offline=True)
    p.set_default_timeout(9700)
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.on('console',lambda e:errors.append(str(e.text)[:235]) if e.type in ('error','warning') else None)
    p.on('requestfailed',lambda r:paths.append((r.url,r.failure)) if r.failure!='net::ERR_ABORTED' else None)
    def snap(k,d=460):
        p.wait_for_timeout(d);p.screenshot(path=str(art/(k+'.jpg')),type='jpeg',quality=96)
        print(k,p.evaluate('[snowglobe.hidden,frame.className,document.activeElement.id]'),errors,flush=True)
    def quick():
        p.wait_for_selector('#snowglobe')
        if p.locator('#glassSkip').is_visible():p.click('#glassSkip')
        p.wait_for_selector('#snowglobe.settled')
    def drag():
        p.mouse.move(643,577);p.mouse.down()
        p.mouse.move(1320,272,steps=14)
        p.mouse.move(714,472,steps=16);p.mouse.up()
    def photo(name):
        with p.expect_download() as save:p.click('#glassSave')
        dest=art/(name+'.png');save.value.save_as(dest)
        im=Image.open(dest);assert im.size==(1920,1080)
        assert min(ImageStat.Stat(im.convert('RGB')).mean)>26
        assert min(ImageStat.Stat(im.convert('RGB').crop((684,478,1240,684))).mean)>40
        print(name,dest.stat().st_size,im.size,hashlib.sha256(dest.read_bytes()).hexdigest()[:14],flush=True)
        return dest
    try:
        p.goto(sys.argv[1] if len(sys.argv)>1 and sys.argv[1].startswith('file:') else uri)
        assert not p.locator('#skyGlobe').is_visible()
        p.click('#enter');p.click('#skipCine');p.wait_for_selector('#hall.on')
        p.click('#estateMap');snap('map_keepsake')
        p.click('#mapGlobe')
        has=p.evaluate('WINTER_FILMS.includes("orb")')
        if has and 'fast' not in sys.argv:
            p.wait_for_selector('#snowglobe.projection');snap('waiting_globe')
            p.wait_for_selector('#snowglobe.settled',timeout=29000)
            print(p.evaluate('performance.getEntriesByType("resource").map(v=>v.name).filter(v=>/orb|signed|opening/.test(v))'))
        else:quick()
        snap('snowglobe',1750)
        photo('manor_first')
        drag();snap('snowglobe_moving',320)
        p.click('#glassWrite')
        wish='愿那些没来得及说出口的喜欢，也能在明年冬天收到回音。'
        p.fill('#snowglobe input',wish);snap('snowglobe_edit')
        p.press('#snowglobe input','Enter')
        p.click('#glassSwirl');snap('snowglobe_long',1160)
        photo('manor_long')
        p.click('#glassWrite');p.fill('#snowglobe input','作废的一句');p.keyboard.press('Escape')
        p.click('#glassWrite');assert p.input_value('#snowglobe input')==wish
        p.click('#glassCancel');p.keyboard.press('Escape')
        assert p.locator('#mapGlobe').is_visible()
        p.set_viewport_size(dict(width=420,height=237));snap('map_keepsake_sm')
        p.click('#mapFireworks');snap('wish_keepsake_sm',870)
        p.set_viewport_size(dict(width=1920,height=1080));p.click('#writeWish')
        msg='愿我们再见时，都在过喜欢的生活。'
        p.fill('#personalWish',msg);p.press('#personalWish','Enter');snap('wish_keepsake',900)
        p.click('#skyGlobe');quick()
        p.click('#glassWrite');assert p.input_value('#snowglobe input')==msg
        p.click('#glassCancel');snap('snowglobe_my',1510)
        photo('manor_my')
        p.set_viewport_size(dict(width=720,height=405));snap('snowglobe_sm')
        p.click('#glassWrite');snap('snowglobe_sm_edit');p.click('#glassCancel')
        if has:
            p.click('#glassAgain');p.wait_for_timeout(288);p.keyboard.press('Escape')
        else:p.click('#glassExit')
        p.wait_for_function('()=>wishMovie.readyState>=2 && wishMovie.currentTime>.1')
        p.wait_for_timeout(357)
        assert not p.locator('#snowglobe video').count()
        assert p.locator('#wish.on').is_visible() and p.locator('#skyWishText').text_content()==msg
        p.keyboard.press('Escape');p.wait_for_selector('#estateMap')
        assert not errors,errors
        assert not paths,paths
        print('PASS',has,flush=True)
    except Exception:
        snap('snowglobe_error');print(paths);raise
    finally:b.close()


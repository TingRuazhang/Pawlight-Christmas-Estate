from pathlib import Path
import sys
from playwright.sync_api import sync_playwright
from PIL import Image,ImageStat
base=Path(__file__).resolve().parents[2]
out=base/'tests/winter/walk';out.mkdir(exist_ok=True,parents=True)
with sync_playwright() as pp:
    errors=[]
    b=pp.chromium.launch(channel='chrome',headless=True)
    p=b.new_page(viewport=dict(width=1920,height=1080),accept_downloads=True,offline=True)
    p.set_default_timeout(12000)
    p.on('console',lambda msg:errors.append(str(msg.text)[:240]) if msg.type in ['error','warning'] else None)
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.goto(sys.argv[1] if len(sys.argv)>1 else (base/'web/index.html').as_uri())
    def snap(k,d=370):
        p.wait_for_timeout(d);p.screenshot(path=str(out/(k+'.jpg')),type='jpeg',quality=96);print(k,errors,flush=True)
    def save(name):
        p.wait_for_selector('#postDownload:enabled');p.wait_for_timeout(147)
        with p.expect_download() as grab:p.click('#postDownload')
        target=out/(name+'.png');grab.value.save_as(target)
        with Image.open(target) as im:
            assert im.size==(1920,1080) and sum(ImageStat.Stat(im.convert('L')).mean)>55
        print(name,'downloaded',target.stat().st_size,flush=True)
    try:
        p.click('#enter');p.click('#skipCine');p.wait_for_selector('#hall.on')
        p.click('#estateMap');p.click('#mapPrint')
        p.wait_for_selector('#postDownload:enabled');snap('print_page');save('card1')
        p.fill('#postTo','见字如面的你');p.fill('#postSign','十二月的雪')
        p.fill('#postText','愿你生活里有很多个平凡的夜晚，刚打开家门，厨房就有人说，快洗手，最后一道菜马上就好。')
        for s in ('manor','hall','yard','kitchen','station','fireworks','lake'):
            p.click('[data-view="'+s+'"]');p.wait_for_selector('#postDownload:enabled')
        save('card2');snap('letter_desk')
        p.keyboard.press('Escape');assert p.locator('#roomPortal.is-map').is_visible()
        p.click('#mapFireworks');p.wait_for_timeout(1900);snap('wish0')
        p.click('#writeWish');p.fill('#personalWish','愿每一场雪，都有人陪你看。')
        p.press('#personalWish','Enter');p.wait_for_timeout(1000)
        snap('wish1');p.click('#printWish')
        assert p.locator('#postText').input_value()=='愿每一场雪，都有人陪你看。'
        save('cardwish');p.click('#deskExit');p.click('#wishclose');p.click('#restart')
        p.click('#enter');p.click('#skipCine');p.wait_for_selector('#hall.on')
        p.click('#boxHotspot_4');p.click('#openLetterFromGift');p.wait_for_timeout(900)
        with p.expect_download() as grab:p.click('#letterSave')
        target=out/'letterResult.png';grab.value.save_as(target)
        with Image.open(target) as im:assert im.size==(3840,2160)
        p.keyboard.press('Escape');p.wait_for_selector('#hall.on')
        assert not errors,errors
    except Exception:
        snap('desk_error');print(errors);raise
    finally:b.close()

